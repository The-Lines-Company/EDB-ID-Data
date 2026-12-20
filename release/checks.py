"""Release checks for the EDB comparison tool's data.

Runs the checks listed in release/checks_config.py against the working tree and
writes a Markdown report. Errors fail the run (exit 1); warnings are reported
but don't block a release.

Usage (from the repo root):
    python release/checks.py [--report release_report.md] [--json release_checks.json]

The same engine is used in nz-edb-comparison and EDB-Licensed-Data; only
checks_config.py differs. Standard library, pandas and duckdb only.
"""

import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import sys

import duckdb
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
import checks_config as cfg  # noqa: E402

results = []  # (level, file, check, message)


def record(level, file, check, msg):
    results.append({"level": level, "file": file, "check": check, "message": msg})


def ok(file, check, msg=""):
    record("ok", file, check, msg)


def warn(file, check, msg):
    record("warning", file, check, msg)


def err(file, check, msg):
    record("error", file, check, msg)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    if path.endswith(".parquet"):
        return duckdb.connect().execute(f"select * from read_parquet('{path}')").df()
    return pd.read_csv(path, low_memory=False)


def resolve(pattern):
    hits = sorted(glob.glob(pattern))
    return hits[-1] if hits else None


def run_table_check(spec):
    path = resolve(spec["file"])
    name = spec["file"]
    if not path:
        err(name, "exists", "file not found")
        return
    try:
        d = load(path)
    except Exception as e:  # unreadable file
        err(name, "readable", str(e)[:200])
        return
    ok(name, "readable", f"{len(d):,} rows, {len(d.columns)} columns")

    missing = [c for c in spec.get("columns", []) if c not in d.columns]
    if missing:
        err(name, "columns", f"missing columns: {', '.join(missing)}")
    else:
        ok(name, "columns")

    lo, hi = spec.get("rows", (None, None))
    if lo is not None and len(d) < lo:
        err(name, "rows", f"{len(d)} rows, expected at least {lo}")
    if hi is not None and len(d) > hi:
        err(name, "rows", f"{len(d)} rows, expected at most {hi}")

    key = spec.get("unique")
    if key and not missing:
        dup = d.duplicated(key).sum()
        (err if dup else ok)(name, "unique", f"{dup} duplicate {'/'.join(key)} rows" if dup else "")

    for col, (vmin, vmax) in spec.get("ranges", {}).items():
        cols = [c for c in d.columns if c == col or (col.endswith("*") and c.startswith(col[:-1]))]
        for c in cols:
            v = pd.to_numeric(d[c], errors="coerce").dropna()
            bad = v[(v < vmin) | (v > vmax)]
            if len(bad):
                err(name, f"range {c}", f"{len(bad)} values outside {vmin}–{vmax} (eg {bad.iloc[0]})")

    for col in spec.get("not_null", []):
        if col in d.columns:
            n = d[col].isna().sum()
            if n:
                err(name, f"not null {col}", f"{n} missing values")

    cov = spec.get("coverage")
    if cov:
        col, n_min, where = cov["column"], cov["at_least"], cov.get("latest_of")
        dd = d
        if where and where in d.columns:
            dd = d[d[where] == d[where].max()]
        n = dd[col].nunique()
        label = f" in latest {where} ({dd[where].max()})" if where else ""
        (err if n < n_min else ok)(name, "coverage", f"{n} distinct {col}{label}, expected at least {n_min}")

    jump = spec.get("yoy_jump")
    if jump:
        g, t, cols, limit = jump["by"], jump["time"], jump["columns"], jump["limit_pct"]
        last = d[t].max()
        cur = d[d[t] == last].set_index(g)
        prev = d[d[t] == last - 1].set_index(g)
        for c in cols:
            if c not in d.columns:
                continue
            a = pd.to_numeric(cur[c], errors="coerce")
            b = pd.to_numeric(prev[c], errors="coerce").reindex(a.index)
            ch = (100 * (a / b - 1)).dropna()
            big = ch[ch.abs() > limit]
            for k, v in big.items():
                warn(name, f"year-on-year {c}", f"{k}: {v:+.0f}% from {int(last - 1)} to {int(last)}")

    tot = spec.get("total_row")
    if tot:
        col, label, cols, tol = tot["column"], tot["label"], tot["sum_columns"], tot["tolerance_pct"]
        rest = d[(d[col] != label) & ~d[col].isin(tot.get("exclude", []))]
        row = d[d[col] == label]
        if row.empty:
            err(name, "total row", f"no '{label}' row")
        for c in cols:
            if row.empty:
                break
            s, t = pd.to_numeric(rest[c], errors="coerce").sum(), float(row[c].iloc[0])
            gap = 100 * abs(s - t) / t if t else 0
            (warn if gap > tol else ok)(name, f"total {c}", f"parts sum to {s:,.0f} against {t:,.0f} ({gap:.2f}% apart)")

    fresh = spec.get("fresh")
    if fresh:
        col, months = fresh["column"], fresh["max_age_months"]
        latest = str(d[col].max())
        try:
            if "Q" in latest:
                y, q = latest.split("Q")
                end = dt.date(int(y), int(q) * 3, 1)
            else:
                end = pd.to_datetime(latest).date()
            age = (dt.date.today().year - end.year) * 12 + dt.date.today().month - end.month
            (warn if age > months else ok)(name, "freshness", f"latest {col} {latest}, {age} months old (limit {months})")
        except Exception:
            warn(name, "freshness", f"couldn't read latest {col} '{latest}'")


def run_manifest_check(spec):
    path, fcol, scol = spec["manifest"], spec["file_column"], spec["sha_column"]
    if not os.path.exists(path):
        err(path, "manifest", "manifest not found")
        return
    m = pd.read_csv(path)
    base = spec.get("base", "")
    bad = 0
    for _, r in m.iterrows():
        f = os.path.join(base, str(r[fcol])) if base else str(r[fcol])
        if not os.path.exists(f):
            err(path, "manifest file", f"{f} listed but missing")
            bad += 1
        elif sha256(f) != r[scol]:
            err(path, "manifest hash", f"{f} doesn't match its recorded SHA-256")
            bad += 1
    if not bad:
        ok(path, "manifest", f"{len(m)} files present and matching")


def run_custom(fn):
    try:
        fn(ok, warn, err, load, resolve)
    except Exception as e:
        err(fn.__name__, "custom check", f"raised {type(e).__name__}: {str(e)[:200]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", default="release_report.md")
    ap.add_argument("--json", default="release_checks.json")
    a = ap.parse_args()

    for spec in cfg.TABLES:
        run_table_check(spec)
    for spec in getattr(cfg, "MANIFESTS", []):
        run_manifest_check(spec)
    for fn in getattr(cfg, "CUSTOM", []):
        run_custom(fn)

    errors = [r for r in results if r["level"] == "error"]
    warnings = [r for r in results if r["level"] == "warning"]
    n_ok = sum(r["level"] == "ok" for r in results)
    lines = [f"## Release checks: {cfg.REPO}", "",
             f"{len(errors)} errors, {len(warnings)} warnings, {n_ok} passed.", ""]
    for title, rows in (("Errors (block a release)", errors), ("Warnings (review before approving)", warnings)):
        if rows:
            lines += [f"### {title}", "", "| File | Check | Detail |", "|---|---|---|"]
            lines += [f"| `{r['file']}` | {r['check']} | {r['message']} |" for r in rows]
            lines.append("")
    passed = [r for r in results if r["level"] == "ok"]
    lines += ["<details><summary>Passed checks</summary>", "", "| File | Check | Detail |", "|---|---|---|"]
    lines += [f"| `{r['file']}` | {r['check']} | {r['message']} |" for r in passed]
    lines += ["", "</details>"]
    report = "\n".join(lines) + "\n"
    open(a.report, "w").write(report)
    json.dump(results, open(a.json, "w"), indent=1)
    p = os.environ.get("GITHUB_STEP_SUMMARY")
    if p:
        open(p, "a").write(report)
    print(report)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
