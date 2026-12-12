"""Build a release candidate: a manifest of the bundled files, a data bundle
(zip) and release notes comparing with the previous approved release.

Usage (from the repo root):
    python release/build_release.py --version v2026.12.12 --out dist \
        [--previous previous_manifest.json] [--checks release_report.md] [--notes "text"]

Writes dist/manifest.json, dist/<repo>-<version>-data.zip and dist/release_notes.md.
"""
import argparse, datetime as dt, glob, hashlib, json, os, subprocess, sys, zipfile

sys.path.insert(0, os.path.dirname(__file__))
import checks_config as cfg  # noqa: E402


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def rows(path):
    if not path.endswith(".csv"):
        return None
    with open(path, "rb") as fh:
        return max(sum(1 for _ in fh) - 1, 0)


ap = argparse.ArgumentParser()
ap.add_argument("--version", required=True)
ap.add_argument("--out", default="dist")
ap.add_argument("--previous")
ap.add_argument("--checks")
ap.add_argument("--notes", default="")
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

files = sorted({f for pat in cfg.BUNDLE for f in glob.glob(pat)})
commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
manifest = {
    "repo": cfg.REPO, "version": a.version, "commit": commit,
    "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    "files": {f: {"sha256": sha256(f), "bytes": os.path.getsize(f), "rows": rows(f)} for f in files},
}
json.dump(manifest, open(os.path.join(a.out, "manifest.json"), "w"), indent=1)

zpath = os.path.join(a.out, f"{cfg.REPO}-{a.version}-data.zip")
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
    for f in files:
        z.write(f)
    z.write(os.path.join(a.out, "manifest.json"), "manifest.json")

prev = json.load(open(a.previous)) if a.previous and os.path.exists(a.previous) else None
lines = [f"# {cfg.REPO} {a.version}", "", f"Built from commit `{commit[:10]}` on {manifest['built_at'][:10]}.", ""]
if a.notes:
    lines += [a.notes, ""]
lines += ["## Changes since the last approved release", ""]
if not prev:
    lines += ["First release: no earlier approved release to compare with.", ""]
else:
    pf, nf = prev["files"], manifest["files"]
    added = sorted(set(nf) - set(pf))
    removed = sorted(set(pf) - set(nf))
    changed = sorted(f for f in set(nf) & set(pf) if nf[f]["sha256"] != pf[f]["sha256"])
    lines.append(f"Compared with {prev['version']} (commit `{prev['commit'][:10]}`).")
    lines.append("")
    if not (added or removed or changed):
        lines.append("No bundled file has changed.")
    for f in added:
        lines.append(f"- Added `{f}` ({nf[f]['rows']} rows)" if nf[f]["rows"] is not None else f"- Added `{f}`")
    for f in removed:
        lines.append(f"- Removed `{f}`")
    for f in changed:
        r0, r1 = pf[f].get("rows"), nf[f]["rows"]
        lines.append(f"- Changed `{f}`" + (f" ({r0} → {r1} rows)" if r0 is not None and r1 is not None else ""))
    lines.append("")
if a.checks and os.path.exists(a.checks):
    lines += [open(a.checks).read(), ""]
lines += ["## Files in this release", "", "| File | Rows | SHA-256 |", "|---|---:|---|"]
lines += [f"| `{f}` | {v['rows'] if v['rows'] is not None else ''} | `{v['sha256'][:12]}` |" for f, v in manifest["files"].items()]
lines += ["", "Approving: review the warnings above, then publish this draft release. "
          "Approved pages use only published releases."]
open(os.path.join(a.out, "release_notes.md"), "w").write("\n".join(lines) + "\n")
print(f"{len(files)} files bundled into {zpath}")
