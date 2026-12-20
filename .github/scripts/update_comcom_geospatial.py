"""Check ComCom for a newer EDB zone substation geospatial file (GeoPackage) and,
if there is one, stage it in the working tree for the workflow to raise as a
pull request.

The file is published on ComCom's "Information disclosed by electricity
distributors" page under the Geospatial heading, one per disclosure year, named
like EDB_ID_zone_substations_geospatial_2026.09.1.gpkg. It holds the network
boundaries and zone substation layers that EDBs disclose under ID (2024 targeted
ID review).

Run from the repo root. Writes:
- GITHUB_OUTPUT: new=true|false, date=<YYYY-MM-DD>, sha=<first 8 of SHA-256>,
  sha256=<full>, reissue=true|false
- pr_body.md (outside the repo, path from PR_BODY env) describing the file
- the job summary (same text as the PR body, or a one-line 'no new file')

When a newer file exists (newer date, or the same date with a different
SHA-256, i.e. a re-issue) it:
1. downloads the GeoPackage to geospatial/comcom/EDB_ID_zone_substations_<date>.gpkg
   (earlier years are kept, because boundaries can change between years)
2. checks it is a valid GeoPackage and lists its layers, feature counts and
   geometry types
3. records it in geospatial/comcom/manifest.csv (date, file, source URL,
   SHA-256, size, retrieval date)

Never commits or pushes; the workflow does that on a new branch.
Uses only requests and the standard library (sqlite3 reads the GeoPackage).
"""

import csv
import datetime as dt
import hashlib
import os
import re
import sqlite3
import sys
import tempfile
from urllib.parse import urljoin, urlparse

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
# ComCom writes the day without a leading zero (2026.09.1), so allow 1 or 2 digits.
GPKG_RE = re.compile(
    r'href="([^"]*EDB_ID_zone_substations_geospatial_(\d{4})[-._](\d{1,2})[-._](\d{1,2})\.gpkg)"',
    re.I,
)
OUT_DIR = os.path.join("geospatial", "comcom")
MANIFEST = os.path.join(OUT_DIR, "manifest.csv")
MANIFEST_COLS = ["date", "file", "source_url", "sha256", "bytes", "retrieved"]
GPKG_MAGIC = b"SQLite format 3\x00"
# Columns that might name the EDB in a layer, checked case-insensitively.
EDB_COL_CANDIDATES = ["edb", "edb_name", "edbname", "name", "company", "network", "distributor"]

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


def find_links(html):
    """Map YYYY-MM-DD -> absolute URL for every GeoPackage link on the page."""
    found = {}
    for href, y, m, d in GPKG_RE.findall(html):
        found[f"{y}-{int(m):02d}-{int(d):02d}"] = urljoin(PAGE + "/", href)
    return found


def read_manifest():
    if not os.path.exists(MANIFEST):
        return []
    with open(MANIFEST, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def write_manifest(rows):
    os.makedirs(OUT_DIR, exist_ok=True)
    rows = sorted(rows, key=lambda r: r["date"])
    with open(MANIFEST, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=MANIFEST_COLS)
        w.writeheader()
        w.writerows(rows)


def profile_gpkg(path):
    """Return a list of dicts describing each feature layer, or fail if not a GeoPackage."""
    with open(path, "rb") as fh:
        if fh.read(16) != GPKG_MAGIC:
            fail("download is not a GeoPackage (not an SQLite file); ComCom may have changed the format")
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        tables = {r[0] for r in con.execute("select name from sqlite_master where type='table'")}
        if "gpkg_contents" not in tables:
            fail("file is SQLite but has no gpkg_contents table, so it is not a GeoPackage")
        layers = []
        geom_types = {}
        if "gpkg_geometry_columns" in tables:
            geom_types = {
                t: g for t, g in con.execute(
                    "select table_name, geometry_type_name from gpkg_geometry_columns")
            }
        srs = {
            t: s for t, s in con.execute("select table_name, srs_id from gpkg_contents")
        }
        for (name,) in con.execute(
            "select table_name from gpkg_contents where data_type='features' order by table_name"
        ):
            q = name.replace('"', '""')
            n = con.execute(f'select count(*) from "{q}"').fetchone()[0]
            cols = [r[1] for r in con.execute(f'pragma table_info("{q}")')]
            edb_col = next(
                (c for cand in EDB_COL_CANDIDATES for c in cols if c.lower() == cand), None
            )
            edbs = None
            if edb_col:
                ec = edb_col.replace('"', '""')
                edbs = con.execute(f'select count(distinct "{ec}") from "{q}"').fetchone()[0]
            layers.append({
                "layer": name, "features": n, "geometry": geom_types.get(name, "?"),
                "srs": srs.get(name, "?"), "edb_col": edb_col, "edbs": edbs, "columns": cols,
            })
    finally:
        con.close()
    if not layers:
        fail("GeoPackage has no feature layers")
    if all(l["features"] == 0 for l in layers):
        fail("every layer in the GeoPackage is empty")
    return layers


def main():
    # 1. Find the newest GeoPackage on ComCom
    html = get(PAGE, timeout=60).text
    found = find_links(html)
    if not found:
        fail("no EDB_ID_zone_substations_geospatial_*.gpkg link on the ComCom page "
             "(layout, naming or format may have changed)")
    new_date = max(found)
    new_url = found[new_date]
    set_output(date=new_date)
    out(f"Latest ComCom geospatial file: {new_date} ({new_url})")

    manifest = read_manifest()
    known = {r["date"]: r for r in manifest}

    # 2. Download it and compare with what we already hold
    data = get(new_url, timeout=300).content
    sha = hashlib.sha256(data).hexdigest()
    reissue = False
    prev_sha = known.get(new_date, {}).get("sha256")
    if new_date in known:
        if known[new_date]["sha256"] == sha:
            out(f"No new file: {new_date} already held with the same SHA-256.")
            set_output(new="false")
            write_summary()
            return
        reissue = True
    elif known and new_date < max(known):
        out(f"No new file: latest on ComCom ({new_date}) is older than the newest held ({max(known)}).")
        set_output(new="false")
        write_summary()
        return
    set_output(sha=sha[:8], sha256=sha, reissue=str(reissue).lower())

    # 3. Validate before writing into the repo
    with tempfile.NamedTemporaryFile(suffix=".gpkg", delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name
    layers = profile_gpkg(tmp_path)

    os.makedirs(OUT_DIR, exist_ok=True)
    fname = f"EDB_ID_zone_substations_{new_date}.gpkg"
    dest = os.path.join(OUT_DIR, fname)
    os.replace(tmp_path, dest)

    known[new_date] = {
        "date": new_date, "file": fname, "source_url": new_url, "sha256": sha,
        "bytes": str(len(data)), "retrieved": dt.date.today().isoformat(),
    }
    write_manifest(list(known.values()))

    # 4. Describe it
    lines.clear()
    kind = "re-issue of" if reissue else "new"
    out(f"## ComCom EDB geospatial data: {kind} {new_date} release")
    out("")
    out(f"- Source: {new_url}")
    out(f"- Stored as `{dest}` ({len(data) / 1e6:.1f} MB)")
    out(f"- SHA-256: `{sha}`")
    if reissue:
        out(f"- Replaces the earlier file held for this date (previous SHA-256 `{prev_sha}`); "
            "ComCom re-issued it.")
    out("")
    out("| Layer | Geometry | Features | EDBs | CRS (srs_id) |")
    out("|---|---|---:|---:|---|")
    for l in layers:
        edbs = f"{l['edbs']} (`{l['edb_col']}`)" if l["edb_col"] else "n/a"
        out(f"| {l['layer']} | {l['geometry']} | {l['features']:,} | {edbs} | {l['srs']} |")
    out("")
    for l in layers:
        out(f"<details><summary>{l['layer']} columns</summary>\n\n{', '.join(l['columns'])}\n\n</details>")
    other = sorted(d for d in found if d != new_date and d not in known)
    if other:
        out("")
        out(f"Earlier releases on the page not held here: {', '.join(other)} (not downloaded).")

    body_path = os.environ.get("PR_BODY")
    if body_path:
        with open(body_path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    set_output(new="true")
    write_summary()


if __name__ == "__main__":
    main()
