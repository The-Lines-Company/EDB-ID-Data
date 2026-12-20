"""Fetch 2023 Census SA1 datasets and SA1 boundaries from Stats NZ Datafinder
(Koordinates API) into community/census2023/.

Each dataset is found by exact title (so layer IDs never need hard-coding),
exported through the Koordinates exports API, and stored as:
- boundaries: SA1 2023 generalised polygons as a GeoPackage (EPSG:2193)
- census tables: Parquet with the geometry column dropped (the SA1 code joins
  them to the boundaries), plus each dataset's lookup table (CSV, taken from the export zip)
- manifest.csv: title, layer ID, file, SHA-256, rows, columns, retrieval date

Needs STATSNZ_DATAFINDER_KEY in the environment; the key is never printed or
written to disk. Writes GITHUB_OUTPUT changed=true|false and a job summary.
Stats NZ data is licensed CC BY 4.0 (attribute Stats NZ).
"""

import csv
import datetime as dt
import hashlib
import io
import json
import os
import sqlite3
import sys
import tempfile
import time
import urllib.parse
import zipfile

import duckdb
import requests

BASE = "https://datafinder.stats.govt.nz"
API = f"{BASE}/services/api/v1.x"
OUT = os.path.join("community", "census2023")
MANIFEST = os.path.join(OUT, "manifest.csv")
COLS = ["title", "layer_id", "file", "sha256", "rows", "columns", "retrieved"]

BOUNDARY = ("Statistical Area 1 2023 (generalised)", "sa1_2023_generalised.gpkg")
TABLES = [
    ("2023 Census totals by topic for dwellings by statistical area 1", "dwellings_sa1"),
    ("2023 Census totals by topic for households by statistical area 1", "households_sa1"),
    ("2023 Census totals by topic for individuals by statistical area 1 – part 1",
     "individuals_sa1_part1"),
    ("2023 Census totals by topic for individuals by statistical area 1 – part 2",
     "individuals_sa1_part2"),
    ("2023 Census totals by topic for families and extended families by statistical area 1",
     "families_sa1"),
    # Meshblock to SA1, SA2, ward, territorial authority, regional council, urban/rural (a table, no geometry)
    ("Geographic Areas Table 2023", "geographic_areas_2023"),
]
# Optional: only fetch these (comma-separated stems; "sa1_boundaries" for the boundary file). Empty or "all" = everything.
ONLY = {x.strip() for x in os.environ.get("ONLY", "").split(",") if x.strip() and x.strip() != "all"}
MAX_BYTES = 95 * 1024 * 1024  # stay under GitHub's 100 MB file limit

KEY = os.environ.get("STATSNZ_DATAFINDER_KEY", "").strip()
S = requests.Session()
S.headers.update({
    "Authorization": f"key {KEY}",
    "User-Agent": "TLC-nz-edb-comparison/1.0 (+https://github.com/The-Lines-Company/nz-edb-comparison)",
})
lines = []


def out(t=""):
    print(t.replace(KEY, "***") if KEY else t)
    lines.append(t.replace(KEY, "***") if KEY else t)


def finish(changed, code=0):
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a") as fh:
            fh.write(f"changed={'true' if changed else 'false'}\n")
    p = os.environ.get("GITHUB_STEP_SUMMARY")
    if p:
        with open(p, "a") as fh:
            fh.write("\n".join(lines) + "\n")
    sys.exit(code)


def fail(msg):
    out(f"**Failed:** {msg}")
    finish(False, 1)


def get(url, **kw):
    if urllib.parse.urlparse(url).hostname != "datafinder.stats.govt.nz":
        fail(f"refusing to fetch from {urllib.parse.urlparse(url).hostname}")
    r = S.get(url, timeout=kw.pop("timeout", 120), **kw)
    if r.status_code != 200:
        fail(f"HTTP {r.status_code} from {url.split('?')[0]}: {r.text[:200]}")
    return r


def find_layer(title):
    """Return the catalogue item (layer or table) whose title matches exactly (case-insensitive)."""
    r = get(f"{API}/data/", params={"q": title, "page_size": 50})
    items = r.json()
    items = items.get("results", items) if isinstance(items, dict) else items
    norm = lambda s: " ".join(s.replace("–", "-").lower().split())
    hits = [i for i in items if norm(i.get("title", "")) == norm(title)]
    if len(hits) != 1:
        found = "; ".join(i.get("title", "?") for i in items[:8])
        fail(f"expected one item titled '{title}', found {len(hits)}. Search returned: {found}")
    return hits[0]


def is_table(item):
    return str(item.get("kind") or item.get("type") or "").lower() == "table"


def export(item, fmt):
    """Run a Koordinates export of one layer or table and return the zip bytes."""
    layer_id = item["id"]
    table = is_table(item)
    url = f"{API}/{'tables' if table else 'layers'}/{layer_id}/"
    body = {"formats": {"table" if table else "vector": fmt}, "items": [{"item": url}]}
    if not table:
        body["crs"] = "EPSG:2193"
    r = S.post(f"{API}/exports/", json=body, timeout=120)
    if r.status_code not in (200, 201, 202):
        fail(f"export request for layer {layer_id} failed: HTTP {r.status_code} {r.text[:300]}")
    job = r.json()
    url = job.get("url") or f"{API}/exports/{job['id']}/"
    for _ in range(120):  # up to 20 minutes
        job = get(url).json()
        state = job.get("state")
        if state == "complete":
            break
        if state in ("error", "cancelled", "gone"):
            fail(f"export of layer {layer_id} ended in state '{state}'")
        time.sleep(10)
    else:
        fail(f"export of layer {layer_id} did not finish in 20 minutes")
    return get(job["download_url"], timeout=600).content


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    if not KEY:
        fail("STATSNZ_DATAFINDER_KEY is not set")
    os.makedirs(OUT, exist_ok=True)
    old = {}
    if os.path.exists(MANIFEST):
        with open(MANIFEST, newline="") as fh:
            old = {r["file"]: r for r in csv.DictReader(fh)}
    rows, changed = [], False
    today = dt.date.today().isoformat()
    out("## Stats NZ 2023 Census (SA1) fetch")
    out("")
    out("| Dataset | Layer | File | Rows | Columns | Status |")
    out("|---|---:|---|---:|---:|---|")

    con = duckdb.connect()
    # 1. SA1 boundaries as GeoPackage
    title, fname = BOUNDARY
    if not ONLY or "sa1_boundaries" in ONLY:
        fetch_boundary(title, fname, rows, today)
    else:
        out(f"| {title} | | | | | skipped (ONLY) |")

    # 2. Census and geography tables: CSV export -> Parquet without geometry
    for title, stem in TABLES:
        if ONLY and stem not in ONLY:
            out(f"| {title} | | | | | skipped (ONLY) |")
            continue
        fetch_table(con, title, stem, rows, today)

    for r in rows:
        prev = old.get(r["file"])
        status = "unchanged" if prev and prev["sha256"] == r["sha256"] else ("updated" if prev else "new")
        if status != "unchanged":
            changed = True
        else:
            r["retrieved"] = prev["retrieved"]
        out(f"| {r['title']} | {r['layer_id']} | `{r['file']}` | {r['rows']} | {r['columns']} | {status} |")

    if changed:
        merged = dict(old)
        merged.update({r["file"]: r for r in rows})
        with open(MANIFEST, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=COLS)
            w.writeheader()
            w.writerows(merged.values())
    out("")
    out("Source: Stats NZ Datafinder, licensed CC BY 4.0.")
    finish(changed)


def fetch_boundary(title, fname, rows, today):
    item = find_layer(title)
    lid = item["id"]
    z = zipfile.ZipFile(io.BytesIO(export(item, "application/x-ogc-gpkg")))
    gpkg = [n for n in z.namelist() if n.lower().endswith(".gpkg")]
    if len(gpkg) != 1:
        fail(f"boundary export had {len(gpkg)} GeoPackages: {z.namelist()}")
    dest = os.path.join(OUT, fname)
    with open(dest, "wb") as fh:
        fh.write(z.read(gpkg[0]))
    if os.path.getsize(dest) > MAX_BYTES:
        fail(f"{fname} is {os.path.getsize(dest) / 1e6:.0f} MB, over the 95 MB limit")
    with open(dest, "rb") as fh:
        if fh.read(16) != b"SQLite format 3\x00":
            fail(f"{fname} is not a GeoPackage")
    lite = sqlite3.connect(f"file:{dest}?mode=ro", uri=True)
    layer = lite.execute("select table_name from gpkg_contents where data_type='features'").fetchone()[0]
    n = lite.execute(f'select count(*) from "{layer}"').fetchone()[0]
    lite.close()
    rows.append(dict(title=title, layer_id=lid, file=dest, sha256=sha(dest), rows=n,
                     columns="", retrieved=today))


def fetch_table(con, title, stem, rows, today):
    item = find_layer(title)
    lid = item["id"]
    z = zipfile.ZipFile(io.BytesIO(export(item, "text/csv")))
    names = z.namelist()
    lookups = [n for n in names if n.lower().endswith(".csv") and "lookup" in n.lower()]
    csvs = [n for n in names if n.lower().endswith(".csv") and n not in lookups]
    if len(csvs) != 1:
        fail(f"{title}: expected one data CSV in the export, found {len(csvs)}: {names}")
    with tempfile.TemporaryDirectory() as td:
        src = z.extract(csvs[0], td)
        dest = os.path.join(OUT, f"{stem}.parquet")
        reader = f"read_csv('{src}', all_varchar=true, header=true, max_line_size=200000000)"
        cols = [r[0] for r in con.execute(f"describe select * from {reader}").fetchall()]
        keep = [c for c in cols if c.upper() not in ("WKT", "GEOMETRY", "SHAPE")]
        sel = ", ".join(f'"{c}"' for c in keep)
        con.execute(f"copy (select {sel} from {reader}) "
                    f"to '{dest}' (format parquet, compression zstd)")
        n = con.execute(f"select count(*) from '{dest}'").fetchone()[0]
    if os.path.getsize(dest) > MAX_BYTES:
        fail(f"{dest} is over the 95 MB limit")
    rows.append(dict(title=title, layer_id=lid, file=dest, sha256=sha(dest), rows=n,
                     columns=len(keep), retrieved=today))
    for lname in lookups:
        adest = os.path.join(OUT, "lookups", os.path.basename(lname))
        os.makedirs(os.path.dirname(adest), exist_ok=True)
        with open(adest, "wb") as fh:
            fh.write(z.read(lname))
        rows.append(dict(title=f"{title} (lookup)", layer_id=lid, file=adest,
                         sha256=sha(adest), rows="", columns="", retrieved=today))


if __name__ == "__main__":
    main()
