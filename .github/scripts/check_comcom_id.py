"""Test whether GitHub's runners can reach ComCom's EDB ID data page and download
the latest consolidated dataset. Read-only: writes a report to the job summary
and commits nothing.

Steps
1. Fetch the ComCom 'Information disclosed by electricity distributors' page.
2. Find every link to EDB_ID_Full_*.parquet and pick the newest by the date in
   the file name (ComCom uses both 2026-09-01 and 2026.09.01 styles).
3. Compare with the newest EDB_ID_Full_*.parquet held at the repo root.
4. Download the newest ComCom file and report size, SHA-256, row count, columns,
   disclosure-year coverage and EDB count.
5. Try the data dictionary and version history JSON links on the same page.
"""

import glob
import hashlib
import io
import os
import re
import sys
from urllib.parse import urljoin

import requests

PAGE = (
    "https://www.comcom.govt.nz/regulated-industries/electricity-lines/"
    "electricity-distributor-performance-and-data/"
    "information-disclosed-by-electricity-distributors"
)
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; TLC-EDB-ID-Data/1.0; "
        "+https://github.com/The-Lines-Company/EDB-ID-Data)"
    )
}
FULL_RE = re.compile(r'href="([^"]*EDB_ID_Full_(\d{4})[-.](\d{2})[-.](\d{2})\.parquet)"', re.I)
JSON_RE = re.compile(r'href="([^"]*EDB_ID_(Data_Dictionary|Version_History)\.json)"', re.I)

summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
lines = []


def out(text=""):
    print(text)
    lines.append(text)


def finish(code):
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    sys.exit(code)


out("## ComCom EDB ID data: access test")
out()

# 1. Page
try:
    r = requests.get(PAGE, headers=HEADERS, timeout=60)
except Exception as exc:  # network-level block shows up here
    out(f"**Page fetch failed:** {type(exc).__name__}: {exc}")
    finish(1)
out(f"- Page: HTTP {r.status_code}, {len(r.content):,} bytes")
if r.status_code != 200:
    out("- **ComCom refused the runner.** Option 2 will not work as is.")
    out(f"- First 300 characters of the response: `{r.text[:300]!r}`")
    finish(1)
html = r.text

# 2. Links
found = {}
for href, y, m, d in FULL_RE.findall(html):
    found[f"{y}-{m}-{d}"] = urljoin(PAGE, href)
if not found:
    out("- **No EDB_ID_Full_*.parquet link found on the page.** The page layout or file naming may have changed.")
    finish(1)
latest_date = max(found)
latest_url = found[latest_date]
out(f"- Parquet links found: {len(found)} ({', '.join(sorted(found))})")
out(f"- Newest on ComCom: `{latest_url.rsplit('/', 1)[-1]}` dated {latest_date}")
out(f"- URL: {latest_url}")

# 3. Repo comparison
held = []
for path in glob.glob("EDB_ID_Full_*.parquet"):
    mm = re.search(r"(\d{4})[-.](\d{2})[-.](\d{2})", path)
    if mm:
        held.append("-".join(mm.groups()))
held_latest = max(held) if held else None
out(f"- Newest in repo: {held_latest or 'none'}")
out(f"- **New release available: {'yes' if not held_latest or latest_date > held_latest else 'no'}**")
out()

# 4. Download and inspect
try:
    f = requests.get(latest_url, headers=HEADERS, timeout=300)
except Exception as exc:
    out(f"**Download failed:** {type(exc).__name__}: {exc}")
    finish(1)
out(f"- Download: HTTP {f.status_code}, {len(f.content):,} bytes, content-type {f.headers.get('content-type')}")
if f.status_code != 200 or not f.content.startswith(b"PAR1"):
    out("- **Download did not return a parquet file.**")
    finish(1)
out(f"- SHA-256: `{hashlib.sha256(f.content).hexdigest()}`")

import pyarrow.parquet as pq  # noqa: E402

table = pq.read_table(io.BytesIO(f.content))
df = table.to_pandas()
out(f"- Rows: {len(df):,}; columns: {len(df.columns)}")
out(f"- Columns: {', '.join(df.columns)}")
if "disc_yr" in df.columns:
    counts = df.groupby("disc_yr").size().sort_index()
    out(f"- Disclosure years: {counts.index.min()} to {counts.index.max()}")
    out("- Rows in the last four disclosure years: "
        + "; ".join(f"{k}: {v:,}" for k, v in counts.tail(4).items()))
if "edb" in df.columns:
    out(f"- EDBs: {df['edb'].nunique()}")
    if "disc_yr" in df.columns:
        last = df.loc[df["disc_yr"] == df["disc_yr"].max(), "edb"].unique()
        out(f"- EDBs in latest disclosure year: {len(last)}")
out()

# 5. Supporting JSON
for href, kind in JSON_RE.findall(html):
    url = urljoin(PAGE, href)
    try:
        j = requests.get(url, headers=HEADERS, timeout=60)
        out(f"- {kind.replace('_', ' ')} JSON: HTTP {j.status_code}, {len(j.content):,} bytes ({url})")
    except Exception as exc:
        out(f"- {kind.replace('_', ' ')} JSON failed: {exc}")

out()
out("Result: the runner can reach ComCom and download the dataset. Nothing was committed.")
finish(0)
