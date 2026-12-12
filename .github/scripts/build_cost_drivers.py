"""Cost drivers by zone substation supply area and by EDB: terrain (slope) and
vegetation (land cover), measured over the supply areas EDBs disclose to
ComCom (geospatial/comcom/), i.e. where the network's load is.

Sources (Manaaki Whenua - Landcare Research, LRIS portal, CC BY 4.0):
- "LENZ - Slope": slope in degrees from a 25 m DEM
- the current "LCDB v6" Land Cover Database (mainland), latest year's classes

Raw layers are exported through the LRIS (Koordinates) API with LRIS_API_KEY,
used in a temporary folder and not stored. Writes:
- geospatial/cost_drivers/zone_substation_drivers.csv
- geospatial/cost_drivers/edb_drivers.csv
- geospatial/cost_drivers/manifest.csv (layer ids, titles, dates)
GITHUB_OUTPUT changed=true|false; job summary.
"""
import csv, datetime as dt, glob, io, os, sys, tempfile, time, zipfile

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import rasterio.mask
import requests

BASE = "https://lris.scinfo.org.nz"
API = f"{BASE}/services/api/v1.x"
OUT = os.path.join("geospatial", "cost_drivers")
KEY = os.environ.get("LRIS_API_KEY", "").strip()
S = requests.Session()
S.headers.update({"Authorization": f"key {KEY}",
                  "User-Agent": "TLC-EDB-ID-Data/1.0 (+https://github.com/The-Lines-Company/EDB-ID-Data)"})
GROUPS = {
    "exotic_forest": ["Exotic Forest", "Forest - Harvested"],
    "indigenous_forest": ["Indigenous Forest", "Broadleaved Indigenous Hardwoods"],
    "scrub": ["Manuka and/or Kanuka", "Gorse and/or Broom", "Mixed Exotic Shrubland", "Matagouri or Grey Scrub",
              "Sub Alpine Shrubland", "Fernland"],
    "deciduous_hardwoods": ["Deciduous Hardwoods"],
    "grassland": ["High Producing Exotic Grassland", "Low Producing Grassland", "Tall Tussock Grassland",
                  "Depleted Grassland", "Alpine Grass/Herbfield"],
    "cropping_horticulture": ["Short-rotation Cropland", "Orchard, Vineyard or Other Perennial Crop"],
    "built": ["Built-up Area (settlement)", "Urban Parkland/Open Space", "Transport Infrastructure",
              "Surface Mine or Dump"],
}
lines = []


def out(t=""):
    print(t.replace(KEY, "***") if KEY else t)
    lines.append(t.replace(KEY, "***") if KEY else t)


def finish(changed, code=0):
    for var, text in (("GITHUB_OUTPUT", f"changed={'true' if changed else 'false'}\n"),
                      ("GITHUB_STEP_SUMMARY", "\n".join(lines) + "\n")):
        p = os.environ.get(var)
        if p:
            open(p, "a").write(text)
    sys.exit(code)


def fail(msg):
    out(f"**Failed:** {msg}")
    finish(False, 1)


def get(url, **kw):
    if not url.startswith(BASE):
        fail(f"refusing {url.split('?')[0]}")
    r = S.get(url, timeout=kw.pop("timeout", 120), **kw)
    if r.status_code != 200:
        fail(f"HTTP {r.status_code} from {url.split('?')[0]}: {r.text[:200]}")
    return r


def find(query, pick):
    items = get(f"{API}/data/", params={"q": query, "page_size": 50}).json()
    items = items.get("results", items) if isinstance(items, dict) else items
    hits = [i for i in items if pick(i.get("title", ""))]
    if len(hits) != 1:
        fail(f"expected one LRIS item for '{query}', found {[i.get('title') for i in hits] or [i.get('title') for i in items[:8]]}")
    return hits[0]


def export(item):
    kind = str(item.get("kind") or item.get("type") or "").lower()
    lid = item["id"]
    if kind in ("grid", "raster"):
        fmt = {kind: "image/tiff;subtype=geotiff"}
    else:
        fmt = {"vector": "application/x-ogc-gpkg"}
    body = {"crs": "EPSG:2193", "formats": fmt, "items": [{"item": f"{API}/layers/{lid}/"}]}
    r = S.post(f"{API}/exports/", json=body, timeout=120)
    if r.status_code not in (200, 201, 202):
        fail(f"export of {item.get('title')} refused: HTTP {r.status_code} {r.text[:300]}")
    job = r.json()
    url = job.get("url") or f"{API}/exports/{job['id']}/"
    for _ in range(180):
        job = get(url).json()
        if job.get("state") == "complete":
            break
        if job.get("state") in ("error", "cancelled", "gone"):
            fail(f"export of {item.get('title')} ended '{job.get('state')}'")
        time.sleep(10)
    else:
        fail(f"export of {item.get('title')} took over 30 minutes")
    return get(job["download_url"], timeout=1800).content


def main():
    if not KEY:
        fail("LRIS_API_KEY is not set")
    gp = sorted(glob.glob("geospatial/comcom/EDB_ID_zone_substations_*.gpkg"))[-1]
    zs = gpd.read_file(gp, layer="substation_polygon").to_crs(2193)
    zs["geometry"] = zs.make_valid()
    zs = zs[zs.geometry.notna() & ~zs.geometry.is_empty].reset_index(drop=True)
    zs["zid"] = range(len(zs))
    zs["area_km2"] = zs.area / 1e6
    edb = zs.dissolve("edb").reset_index()[["edb", "geometry"]]
    edb["area_km2"] = edb.area / 1e6
    out(f"## Cost drivers from {os.path.basename(gp)}")
    out(f"- {len(zs)} supply areas, {len(edb)} EDBs")

    slope_item = find("LENZ Slope", lambda t: t.strip().lower() == "lenz - slope")
    lcdb_item = find("LCDB v6", lambda t: t.lower().startswith("lcdb v6") and "land cover database" in t.lower() and "mainland" in t.lower() and "deprecated" not in t.lower() and "trace" not in t.lower())
    out(f"- Slope: {slope_item['title']} (layer {slope_item['id']})")
    out(f"- Land cover: {lcdb_item['title']} (layer {lcdb_item['id']})")

    with tempfile.TemporaryDirectory() as td:
        # Slope
        zipfile.ZipFile(io.BytesIO(export(slope_item))).extractall(os.path.join(td, "slope"))
        tif = [p for p in glob.glob(os.path.join(td, "slope", "**", "*.tif*"), recursive=True)][0]

        def slope_stats(geoms):
            rows = []
            with rasterio.open(tif) as src:
                g = geoms.to_crs(src.crs)
                for geom in g.geometry:
                    try:
                        arr, _ = rasterio.mask.mask(src, [geom], crop=True, filled=False)
                    except ValueError:
                        rows.append((None, None, None)); continue
                    v = arr.compressed().astype(float)
                    v = v[(v >= 0) & (v <= 90)]
                    rows.append((v.mean(), 100 * (v > 15).mean(), 100 * (v > 25).mean()) if v.size else (None, None, None))
            return pd.DataFrame(rows, columns=["slope_mean_deg", "pct_slope_over_15", "pct_slope_over_25"])

        zs = pd.concat([zs, slope_stats(zs)], axis=1)
        edb = pd.concat([edb, slope_stats(edb)], axis=1)
        out("- Slope done")

        # Land cover
        zipfile.ZipFile(io.BytesIO(export(lcdb_item))).extractall(os.path.join(td, "lcdb"))
        gpk = glob.glob(os.path.join(td, "lcdb", "**", "*.gpkg"), recursive=True)[0]
        cols = gpd.read_file(gpk, rows=1).columns
        name_col = sorted(c for c in cols if c.lower().startswith("name_20"))[-1]
        year = name_col.split("_")[-1]
        lc = gpd.read_file(gpk, columns=[name_col], bbox=tuple(zs.total_bounds)).to_crs(2193)
        lc["geometry"] = lc.make_valid()
        g2 = {n: g for g, names in GROUPS.items() for n in names}
        lc["grp"] = lc[name_col].map(g2).fillna("other")
        unknown = sorted(set(lc.loc[lc.grp == "other", name_col]))
        out(f"- Land cover year {year}; classes counted as other: {', '.join(unknown)}")

        def cover(geoms, idcol):
            x = gpd.overlay(geoms[[idcol, "geometry"]], lc[["grp", "geometry"]], how="intersection", keep_geom_type=True)
            x["a"] = x.area
            t = x.pivot_table(index=idcol, columns="grp", values="a", aggfunc="sum").fillna(0)
            share = 100 * t.div(geoms.set_index(idcol).area.reindex(t.index), axis=0)
            share.columns = [f"pct_{c}" for c in share.columns]
            share["pct_woody"] = share[[c for c in share.columns if c in
                                        ("pct_exotic_forest", "pct_indigenous_forest", "pct_scrub", "pct_deciduous_hardwoods")]].sum(axis=1)
            return share.reset_index()

        zs = zs.merge(cover(zs, "zid"), on="zid", how="left")
        edb = edb.merge(cover(edb, "edb"), on="edb", how="left")
        out("- Land cover done")

    os.makedirs(OUT, exist_ok=True)
    keep = ["edb", "name", "area_km2", "slope_mean_deg", "pct_slope_over_15", "pct_slope_over_25"] + \
           sorted(c for c in zs.columns if c.startswith("pct_") and "slope" not in c)
    zs[[c for c in keep if c in zs.columns]].round(2).sort_values(["edb", "name"]).to_csv(
        os.path.join(OUT, "zone_substation_drivers.csv"), index=False)
    ekeep = [c for c in keep if c != "name" and c in edb.columns]
    edb[ekeep].round(2).sort_values("edb").to_csv(os.path.join(OUT, "edb_drivers.csv"), index=False)
    with open(os.path.join(OUT, "manifest.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["input", "title", "lris_layer_id", "detail", "built"])
        w.writerow(["slope", slope_item["title"], slope_item["id"], "degrees, 25 m", dt.date.today().isoformat()])
        w.writerow(["land_cover", lcdb_item["title"], lcdb_item["id"], f"classes as at {year}", dt.date.today().isoformat()])
        w.writerow(["supply_areas", os.path.basename(gp), "", "ComCom ID geospatial", dt.date.today().isoformat()])
    t = edb.set_index("edb")
    if "The Lines Company" in t.index:
        r = t.loc["The Lines Company"]
        out(f"- TLC: mean slope {r.slope_mean_deg:.1f}°, {r.pct_slope_over_15:.0f}% over 15°, woody cover {r.get('pct_woody', float('nan')):.0f}%")
    finish(True)


if __name__ == "__main__":
    main()
