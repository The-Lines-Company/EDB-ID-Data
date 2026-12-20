"""Fetch MBIE's Quarterly Survey of Domestic Electricity Prices (QSDEP) workbook.

Finds the newest qsdep-report-*.xlsx linked from MBIE's electricity cost and
price monitoring page and stores it in pricing/qsdep/ (each release carries the
full history back to 2004, so only the latest is kept), with a manifest.
Writes GITHUB_OUTPUT changed=true|false and a job summary listing the sheets.
MBIE content is licensed CC BY 4.0.
"""
import csv, datetime as dt, glob, hashlib, io, os, re, sys, zipfile
from urllib.parse import urljoin, urlparse
import requests

PAGE = ("https://www.mbie.govt.nz/building-and-energy/energy-and-natural-resources/energy-statistics-and-modelling/"
        "energy-statistics/energy-prices/electricity-cost-and-price-monitoring")
OUT = os.path.join("pricing", "qsdep")
MANIFEST = os.path.join(OUT, "manifest.csv")
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; TLC-nz-edb-comparison/1.0; +https://github.com/The-Lines-Company/nz-edb-comparison)"}
ALLOWED = {"www.mbie.govt.nz", "mbie.govt.nz"}
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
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


def snapshot_date(href):
    m = re.search(r"(\d{1,2})[-_ ]?([A-Za-z]{3})[a-z]*[-_ ]?(\d{4})", href)
    if not m or m.group(2).lower() not in MONTHS:
        return None
    return dt.date(int(m.group(3)), MONTHS[m.group(2).lower()], int(m.group(1)))


out("## MBIE QSDEP fetch")
html = get(PAGE).text
links = {urljoin(PAGE, h) for h in re.findall(r'href="([^"]*qsdep[^"]*\.xlsx)"', html, re.I)}
dated = sorted(((snapshot_date(u), u) for u in links if snapshot_date(u)), reverse=True)
if not dated:
    out(f"**Failed:** no dated QSDEP workbook link on the page ({len(links)} QSDEP xlsx links)"); finish(False, 1)
when, url = dated[0]
data = get(url).content
if data[:2] != b"PK":
    out("**Failed:** download is not an xlsx workbook"); finish(False, 1)
sheets = re.findall(rb'<sheet [^>]*name="([^"]+)"', zipfile.ZipFile(io.BytesIO(data)).read("xl/workbook.xml"))
sha = hashlib.sha256(data).hexdigest()
out(f"- Survey date: {when}  \n- Source: {url}  \n- Sheets: {', '.join(s.decode() for s in sheets)}  \n- SHA-256: `{sha[:12]}`")
old = open(MANIFEST).read() if os.path.exists(MANIFEST) else ""
if sha in old:
    out("- Unchanged"); finish(False)
os.makedirs(OUT, exist_ok=True)
for f in glob.glob(os.path.join(OUT, "qsdep_*.xlsx")):
    os.remove(f)
fname = f"qsdep_{when.isoformat()}.xlsx"
open(os.path.join(OUT, fname), "wb").write(data)
with open(MANIFEST, "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["survey_date", "file", "url", "sha256", "bytes", "retrieved"])
    w.writerow([when.isoformat(), fname, url, sha, len(data), dt.date.today().isoformat()])
out(f"- Stored as `{OUT}/{fname}`")
finish(True)
