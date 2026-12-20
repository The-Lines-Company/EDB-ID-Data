"""Check ComCom for a newer consolidated EDB ID dataset and, if there is one,
stage an update in the working tree for the workflow to raise as a pull request.

Run from the repo root. Writes:
- GITHUB_OUTPUT: new=true|false, date=<YYYY-MM-DD>, sha=<first 8 of SHA-256>, reissue=true|false
- pr_body.md (outside the repo, path from PR_BODY env) describing the release
- the job summary (same text as the PR body, or a one-line 'no new release')

When a newer file exists it:
1. downloads EDB_ID_Full_<date>.parquet (newer date, or the same date with a
   different SHA-256, i.e. a re-issue), EDB_ID_Data_Dictionary.json and
   EDB_ID_Version_History.json to the repo root
2. removes the older EDB_ID_Full_*.parquet
3. rebuilds the metric library with build_metrics.py and copies
   edb_metrics_wide.csv and metric_definitions.csv into the repo
4. compares old and new files (rows by disclosure year, EDBs, metric library)

Never commits or pushes; the workflow does that on a new branch.
"""

import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from urllib.parse import urljoin, urlparse

import duckdb
import pandas as pd
import requests

PAGE = (
    "https://www.comcom.govt.nz/regulated-industries/electricity-lines/"
    "electricity-distributor-performance-and-data/"
    "information-disclosed-by-electricity-distributors"
)
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; TLC-nz-edb-comparison/1.0; "
        "+https://github.com/The-Lines-Company/nz-edb-comparison)"
    )
}
FULL_RE = re.compile(r'href="([^"]*EDB_ID_Full_(\d{4})[-.](\d{2})[-.](\d{2})\.parquet)"', re.I)
JSON_RE = re.compile(r'href="([^"]*(EDB_ID_Data_Dictionary|EDB_ID_Version_History)\.json)"', re.I)

lines = []


def out(text=""):
    print(text)
    lines.append(text)


def set_output(**kw):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            for k, v in kw.items():
                fh.write(f"{k}={v}\n")


def write_summary():
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")


def fail(msg):
    out(f"**Failed:** {msg}")
    write_summary()
    sys.exit(1)


ALLOWED_HOSTS = {"comcom.govt.nz", "www.comcom.govt.nz"}


def check_host(url):
    """Only ever download from ComCom over HTTPS, including after redirects."""
    u = urlparse(url)
    if u.scheme != "https" or (u.hostname or "").lower() not in ALLOWED_HOSTS:
        fail(f"refusing to download from {url} (only https://comcom.govt.nz is allowed)")


def get(url, timeout=120):
    check_host(url)
    r = requests.get(url, headers=HEADERS, timeout=timeout)
    for hop in [*r.history, r]:
        check_host(hop.url)
    if r.status_code != 200:
        fail(f"HTTP {r.status_code} from {url}")
    return r


def file_date(name):
    m = re.search(r"(\d{4})[-.](\d{2})[-.](\d{2})", name)
    return "-".join(m.groups()) if m else None


def profile(path):
    con = duckdb.connect()
    by_year = con.execute(
        f"select cast(disc_yr as int) y, count(*) n from read_parquet('{path}') "
        "where disc_yr is not null group by 1 order by 1"
    ).df().set_index("y")["n"]
    edbs = set(con.execute(f"select distinct edb from read_parquet('{path}')").df()["edb"])
    latest = int(by_year.index.max())
    latest_edbs = set(con.execute(
        f"select distinct edb from read_parquet('{path}') where cast(disc_yr as int)={latest}"
    ).df()["edb"])
    sched = con.execute(
        f"select schedule, cast(disc_yr as int) y, count(*) n from read_parquet('{path}') "
        f"where cast(disc_yr as int) >= {latest - 1} group by 1, 2"
    ).df()
    total = con.execute(f"select count(*) from read_parquet('{path}')").fetchone()[0]
    return {"by_year": by_year, "edbs": edbs, "latest": latest,
            "latest_edbs": latest_edbs, "sched": sched, "rows": total}


# 1. Find the newest release on ComCom
page = get(PAGE, timeout=60)
html = page.text
found = {file_date(h): urljoin(PAGE, h) for h, *_ in FULL_RE.findall(html)}
if not found:
    fail("no EDB_ID_Full_*.parquet link on the ComCom page (layout or naming may have changed)")
new_date = max(found)
new_url = found[new_date]

held = sorted(glob.glob("EDB_ID_Full_*.parquet"), key=file_date)
old_path = held[-1] if held else None
old_date = file_date(old_path) if old_path else None

set_output(date=new_date)
if old_date and new_date < old_date:
    out(f"No new ComCom EDB ID release. Newest on ComCom is {new_date}; repo holds {old_date}.")
    set_output(new="false")
    write_summary()
    sys.exit(0)

# 2. Download and compare checksums. ComCom can re-issue a release under the
# same file name (e.g. adding tables later), so a same-date file is compared
# by SHA-256 against the copy held in the repo.
new_path = f"EDB_ID_Full_{new_date}.parquet"
data = get(new_url, timeout=300).content
if not data.startswith(b"PAR1"):
    fail(f"{new_url} did not return a parquet file")
sha = hashlib.sha256(data).hexdigest()
reissue = old_date == new_date
if reissue:
    with open(old_path, "rb") as fh:
        old_sha = hashlib.sha256(fh.read()).hexdigest()
    if old_sha == sha:
        out(f"No new ComCom EDB ID release. Repo holds {old_path}, identical to ComCom's copy "
            f"(SHA-256 {sha[:16]}...).")
        set_output(new="false")
        write_summary()
        sys.exit(0)
set_output(sha=sha[:8], sha256=sha, reissue=str(reissue).lower())

# 3. Profile the held file, then put the new one in place
old_p = profile(old_path) if old_path else None
for p in held:
    os.remove(p)
with open(new_path, "wb") as fh:
    fh.write(data)
new_p = profile(new_path)

json_files = {}
for href, kind in JSON_RE.findall(html):
    url = urljoin(PAGE, href)
    j = get(url, timeout=60)
    with open(f"{kind}.json", "wb") as fh:
        fh.write(j.content)
    json_files[kind] = url

# 4. Rebuild the metric library
old_wide = pd.read_csv("edb_metrics_wide.csv") if os.path.exists("edb_metrics_wide.csv") else None
with tempfile.TemporaryDirectory() as tmp:
    res = subprocess.run([sys.executable, "build_metrics.py", new_path, tmp],
                         capture_output=True, text=True)
    if res.returncode != 0:
        fail("build_metrics.py failed:\n```\n" + res.stderr[-3000:] + "\n```")
    for name in ("edb_metrics_wide.csv", "metric_definitions.csv"):
        with open(os.path.join(tmp, name), "rb") as src, open(name, "wb") as dst:
            dst.write(src.read())
    audit = pd.read_csv(os.path.join(tmp, "build_audit.csv"))
new_wide = pd.read_csv("edb_metrics_wide.csv")

# 4b. Rebuild the opex benchmarking dashboard's data files (dashboard/), from the new parquet
#     and the metric library just rebuilt. A scheduled task uploads them to the dashboard after merge.
os.makedirs("dashboard", exist_ok=True)
res = subprocess.run([sys.executable, "build_dashboard_opex.py", new_path, "edb_metrics_wide.csv", "dashboard"],
                     capture_output=True, text=True)
if res.returncode != 0:
    fail("build_dashboard_opex.py failed:\n```\n" + res.stderr[-3000:] + "\n```")

# 5. Report
out(f"## ComCom EDB ID release {new_date}" + (" (re-issued under the same file name)" if reissue else ""))
out()
out(f"Automated update from ComCom's [information disclosure page]({PAGE}). "
    "Merged automatically by the workflow once its checks pass; this PR is the record of the change.")
out()
out("### Files")
out(f"- `{new_path}` ({len(data) / 1e6:.1f} MB, {new_p['rows']:,} rows, SHA-256 `{sha[:16]}...`), "
    f"replacing `{old_path or 'none'}`" + (" (same name, different contents)" if reissue else ""))
for kind, url in json_files.items():
    out(f"- `{kind}.json` from {url}")
out("- `edb_metrics_wide.csv` and `metric_definitions.csv` rebuilt with `build_metrics.py`")
out("- `dashboard/edb_opex_id.csv` and `dashboard/id_cpi4.csv` rebuilt with `build_dashboard_opex.py` "
    "(uploaded to the opex benchmarking dashboard by a weekly scheduled task once this PR is merged)")
out()

out("### Rows by disclosure year (last five)")
out("| Disclosure year | Previous file | This release | Change |")
out("|---|---:|---:|---:|")
years = sorted(set(new_p["by_year"].index) | set(old_p["by_year"].index if old_p else []))[-5:]
for y in years:
    o = int(old_p["by_year"].get(y, 0)) if old_p else 0
    n = int(new_p["by_year"].get(y, 0))
    out(f"| {y} | {o:,} | {n:,} | {n - o:+,} |")
out()

out("### EDBs")
out(f"- {len(new_p['edbs'])} EDBs in the file; {len(new_p['latest_edbs'])} in disclosure year {new_p['latest']}")
if old_p:
    added, gone = new_p["edbs"] - old_p["edbs"], old_p["edbs"] - new_p["edbs"]
    if added:
        out(f"- New names: {', '.join(sorted(added))} (check the name mappings)")
    if gone:
        out(f"- Names no longer present: {', '.join(sorted(gone))} (check the name mappings)")
missing = new_p["edbs"] - new_p["latest_edbs"]
if missing:
    out(f"- Not in disclosure year {new_p['latest']}: {', '.join(sorted(missing))}")
out()

# Schedule coverage in the latest disclosure year vs the year before
s = new_p["sched"].pivot_table(index="schedule", columns="y", values="n", fill_value=0)
ly, py = new_p["latest"], new_p["latest"] - 1
if ly in s.columns and py in s.columns:
    s["change"] = s[ly] - s[py]
    flagged = s[(s[ly] == 0) | (s["change"].abs() > 0.2 * s[py].clip(lower=1))]
    out(f"### Schedules with a large change, disclosure year {py} to {ly}")
    if flagged.empty:
        out("None over 20%.")
    else:
        out(f"| Schedule | DY{py} rows | DY{ly} rows | Change |")
        out("|---|---:|---:|---:|")
        for sch, r in flagged.sort_values("change").iterrows():
            out(f"| {sch} | {int(r[py]):,} | {int(r[ly]):,} | {int(r['change']):+,} |")
    out()

out("### Metric library")
bad = audit[~audit["status"].astype(str).str.startswith("ok")]
out(f"- Build audit: {len(audit)} entries, {len(bad)} not ok")
for _, r in bad.head(30).iterrows():
    out(f"  - `{r['metric']}`: {r['status']} ({r['rows']} rows)")
if old_wide is not None:
    out(f"- `edb_metrics_wide.csv`: {len(old_wide):,} rows before, {len(new_wide):,} after")
    yr_col = next((c for c in ("year", "yr", "obs_yr") if c in new_wide.columns), None)
    if yr_col:
        out(f"- Latest year in the library: {old_wide[yr_col].max()} before, {new_wide[yr_col].max()} after")
out()

vh_path = "EDB_ID_Version_History.json"
if os.path.exists(vh_path):
    out("### ComCom version history (latest entries)")
    try:
        vh = json.load(open(vh_path, encoding="utf-8"))
        entries = vh if isinstance(vh, list) else next(
            (v for v in vh.values() if isinstance(v, list)), [vh])
        out("```json")
        out(json.dumps(entries[-5:], indent=1, ensure_ascii=False)[:4000])
        out("```")
    except Exception as exc:
        out(f"Could not parse: {exc}")
    out()

out("### Before merging")
out("- Check `line_changes.csv` for renamed or dropped lines in the new disclosure year "
    "(look for gaps or jumps in the rebuilt series).")
out("- Note any restatements of prior years in the release.")

body_path = os.environ.get("PR_BODY")
if body_path:
    with open(body_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
set_output(new="true")
write_summary()
