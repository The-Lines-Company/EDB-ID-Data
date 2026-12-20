"""Fetch MBIE's Modelled Territorial Authority GDP (MTAGDP) full data table.

Finds the newest "<year>-release" page linked from MBIE's MTAGDP landing page,
downloads the CSV linked there into community/mtagdp/, and records it in a
manifest. Writes GITHUB_OUTPUT changed=true|false and a job summary.
MBIE content is licensed CC BY 4.0 (attribute MBIE). MTAGDP is experimental.
"""
import csv, datetime as dt, hashlib, io, os, re, sys
from urllib.parse import urljoin, urlparse
import requests

LANDING = ("https://www.mbie.govt.nz/business-and-employment/economic-growth/"
           "regional-economic-development/modelled-territorial-authority-gross-domestic-product")
OUT = os.path.join("community", "mtagdp")
MANIFEST = os.path.join(OUT, "manifest.csv")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; TLC-nz-edb-comparison/1.0; +https://github.com/The-Lines-Company/nz-edb-comparison)"}
ALLOWED = {"www.mbie.govt.nz", "mbie.govt.nz"}
lines = []


def out(t=""):
    print(t); lines.append(t)


def finish(changed, code=0):
    for var, text in (("GITHUB_OUTPUT", f"changed={'true' if changed else 'false'}\n"),
                      ("GITHUB_STEP_SUMMARY", "\n".join(lines) + "\n")):
        p = os.environ.get(var)
        if p:
            open(p, "a").write(text)
    sys.exit(code)


def get(url):
    if urlparse(url).hostname not in ALLOWED:
        out(f"**Failed:** refusing {url}"); finish(False, 1)
    r = requests.get(url, headers=HEADERS, timeout=120)
    for hop in [*r.history, r]:
        if urlparse(hop.url).hostname not in ALLOWED:
            out(f"**Failed:** redirected off MBIE to {hop.url}"); finish(False, 1)
    if r.status_code != 200:
        out(f"**Failed:** HTTP {r.status_code} from {url}"); finish(False, 1)
    return r


out("## MBIE MTAGDP fetch")
html = get(LANDING).text
years = {int(y): urljoin(LANDING + "/", h) for h, y in re.findall(r'href="([^"]*?(20\d\d)-release/?)"', html)}
if not years:
    out("**Failed:** no '<year>-release' link on the MTAGDP page"); finish(False, 1)
year = max(years)
page = get(years[year]).text
csvs = [urljoin(years[year], h) for h in re.findall(r'href="([^"]+\.csv)"', page, re.I)]
if not csvs:
    out(f"**Failed:** no CSV link on the {year} release page"); finish(False, 1)
url = csvs[0]
data = get(url).content
text = data.decode("utf-8-sig", errors="replace")
rows = list(csv.reader(io.StringIO(text)))
if len(rows) < 1000 or len(rows[0]) < 3:
    out(f"**Failed:** unexpected file ({len(rows)} rows, header {rows[0] if rows else None})"); finish(False, 1)
sha = hashlib.sha256(data).hexdigest()
old = open(MANIFEST).read() if os.path.exists(MANIFEST) else ""
out(f"- Release: {year}  \n- Source: {url}  \n- Rows: {len(rows) - 1:,}  \n- Columns: {', '.join(rows[0])}  \n- SHA-256: `{sha[:12]}`")
if sha in old:
    out("- Unchanged"); finish(False)
os.makedirs(OUT, exist_ok=True)
fname = f"mtagdp_release_{year}.csv"
open(os.path.join(OUT, fname), "wb").write(data)
with open(MANIFEST, "a", newline="") as fh:
    w = csv.writer(fh)
    if not old:
        w.writerow(["release", "file", "url", "sha256", "bytes", "retrieved"])
    w.writerow([year, f"{OUT}/{fname}", url, sha, len(data), dt.date.today().isoformat()])
out(f"- Stored as `{OUT}/{fname}`")
finish(True)
