"""Cost drivers by zone substation supply area and by EDB: terrain (slope) and
vegetation (land cover), measured over the supply areas EDBs disclose to
ComCom (geospatial/comcom/), i.e. where the network's load is.

Sources (both CC BY 4.0):
- Slope: computed from LINZ's "New Zealand Contour-Interpolated 8m DEM", read
  from the public nz-elevation bucket (no key), at 16 m (one overview down).
- Land cover: the current LCDB v6 (Manaaki Whenua - Landcare Research), read
  page by page from LRIS's WFS service with LRIS_API_KEY (wxs:wfs scope).

Nothing national is stored: each DEM tile and each WFS page is summarised
against the supply areas and discarded. Writes:
- geospatial/cost_drivers/zone_substation_drivers.csv
- geospatial/cost_drivers/edb_drivers.csv
- geospatial/cost_drivers/manifest.csv
GITHUB_OUTPUT changed=true|false; job summary.
"""
import csv, datetime as dt, glob, io, json, os, sys
from urllib.parse import urljoin

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
import requests
from shapely.geometry import box

DEM_COLLECTION = ("https://nz-elevation.s3.ap-southeast-2.amazonaws.com/"
                  "new-zealand/new-zealand-contour/dem_8m/2193/collection.json")
LRIS = "https://lris.scinfo.org.nz"
OUT = os.path.join("geospatial", "cost_drivers")
KEY = os.environ.get("LRIS_API_KEY", "").strip()
SCALE = 2          # read the 8 m DEM at 16 m
PAGE = 5000        # WFS features per request
UA = {"User-Agent": "TLC-nz-edb-comparison/1.0 (+https://github.com/The-Lines-Company/nz-edb-comparison)"}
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
WOODY = ["exotic_forest", "indigenous_forest", "scrub", "deciduous_hardwoods"]
lines = []


def out(t=""):
    t = t.replace(KEY, "***") if KEY else t
    print(t, flush=True)
    lines.append(t)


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


def http_json(url, params=None, headers=None):
    r = requests.get(url, params=params, headers={**UA, **(headers or {})}, timeout=300)
    if r.status_code != 200:
        fail(f"HTTP {r.status_code} from {url.split('?')[0].replace(KEY, '***')}: {r.text[:200].replace(KEY, '***')}")
    return r.json()


# ---------- slope from the LINZ 8 m DEM ----------

def dem_items():
    col = http_json(DEM_COLLECTION)
    links = [urljoin(DEM_COLLECTION, l["href"]) for l in col.get("links", []) if l.get("rel") == "item"]
    if not links:
        fail("no items in the LINZ 8 m DEM collection")
    return links


def slope_tiles(sets):
    """sets: list of (GeoDataFrame, id column). One pass over the DEM tiles that touch any area."""
    accs = [{k: np.zeros(len(g)) for k in ("n", "sum", "gt15", "gt25")} for g, _ in sets]
    union = sets[0][0].geometry.union_all()
    items = dem_items()
    out(f"- DEM: {len(items)} tiles in the LINZ 8 m DEM collection")
    used = 0
    for href in items:
        it = http_json(href)
        asset = next((a for a in it["assets"].values() if str(a.get("href", "")).endswith((".tif", ".tiff"))), None)
        if not asset:
            continue
        with rasterio.open(urljoin(href, asset["href"])) as src:
            tb = box(*src.bounds)
            if not tb.intersects(union):
                continue
            used += 1
            h, w = src.height // SCALE, src.width // SCALE
            z = src.read(1, out_shape=(h, w), resampling=Resampling.average, masked=True).astype("float64")
            tr = src.transform * src.transform.scale(src.width / w, src.height / h)
        gy, gx = np.gradient(z.filled(np.nan), abs(tr.a))
        slope = np.degrees(np.arctan(np.hypot(gx, gy)))
        valid = np.isfinite(slope)
        for (g, _), acc in zip(sets, accs):
            for i in g.sindex.query(tb, predicate="intersects"):
                geom = g.geometry.iloc[i].intersection(tb)
                if geom.is_empty:
                    continue
                v = slope[~geometry_mask([geom], out_shape=(h, w), transform=tr) & valid]
                if v.size:
                    acc["n"][i] += v.size
                    acc["sum"][i] += v.sum()
                    acc["gt15"][i] += (v > 15).sum()
                    acc["gt25"][i] += (v > 25).sum()
        if used % 25 == 0:
            out(f"  - DEM: {used} tiles processed")
    out(f"- DEM: {used} tiles touched supply areas")
    res = []
    for (g, idc), acc in zip(sets, accs):
        n = np.where(acc["n"] > 0, acc["n"], np.nan)
        res.append(pd.DataFrame({idc: g[idc].values, "slope_mean_deg": acc["sum"] / n,
                                 "pct_slope_over_15": 100 * acc["gt15"] / n, "pct_slope_over_25": 100 * acc["gt25"] / n}))
    return res


# ---------- land cover from LCDB v6 via WFS ----------

def lcdb_layer():
    d = http_json(f"{LRIS}/services/api/v1.x/data/", params={"q": "LCDB v6", "page_size": 50},
                  headers={"Authorization": f"key {KEY}"})
    items = d.get("results", d) if isinstance(d, dict) else d
    pick = [i for i in items if i.get("title", "").lower().startswith("lcdb v6") and "land cover database" in i["title"].lower()
            and "mainland" in i["title"].lower() and "trace" not in i["title"].lower() and "deprecated" not in i["title"].lower()]
    if len(pick) != 1:
        fail(f"expected one LCDB v6 land cover layer, found {[i.get('title') for i in pick]}")
    return pick[0]


def lcdb_cover(sets):
    """sets: list of (GeoDataFrame, id column). Returns {id column: area by group}."""
    layer = lcdb_layer()
    wfs = f"{LRIS}/services;key={KEY}/wfs"
    base = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": f"layer-{layer['id']}",
            "outputFormat": "json", "srsName": "EPSG:2193", "count": PAGE}
    first = http_json(wfs, {**base, "count": 1})
    props = first["features"][0]["properties"] if first.get("features") else {}
    names = sorted(k for k in props if k.lower().startswith("name_20"))
    if not names:
        fail(f"no Name_<year> field in LCDB properties: {list(props)[:20]}")
    name_col = names[-1]
    g2 = {n: g for g, ns in GROUPS.items() for n in ns}
    acc = [dict() for _ in sets]
    seen_other, start, total = set(), 0, 0
    while True:
        page = http_json(wfs, {**base, "startIndex": start, "sortBy": "id" if "id" in props else None})
        feats = page.get("features", [])
        if not feats:
            break
        lc = gpd.GeoDataFrame.from_features(feats, crs=2193)
        lc["geometry"] = lc.make_valid()
        lc["grp"] = lc[name_col].map(g2).fillna("other")
        seen_other |= set(lc.loc[lc.grp == "other", name_col].dropna())
        for k, (gdf, idc) in enumerate(sets):
            x = gpd.overlay(gdf[[idc, "geometry"]], lc[["grp", "geometry"]], how="intersection", keep_geom_type=True)
            if len(x):
                s = x.assign(a=x.area).groupby([idc, "grp"]).a.sum()
                for key, v in s.items():
                    acc[k][key] = acc[k].get(key, 0) + v
        total += len(feats)
        start += len(feats)
        if total % 50000 < PAGE:
            out(f"  - land cover: {total:,} polygons read")
        if len(feats) < PAGE:
            break
    out(f"- Land cover: {total:,} polygons from {layer['title']} (layer {layer['id']}), field {name_col}")
    out(f"- Classes counted as other: {', '.join(sorted(seen_other))}")
    res = []
    for k, (gdf, idc) in enumerate(sets):
        s = pd.Series(acc[k], dtype=float)
        t = s.unstack(fill_value=0) if len(s) else pd.DataFrame()
        share = 100 * t.div(gdf.set_index(idc).area.reindex(t.index), axis=0)
        share.columns = [f"pct_{c}" for c in share.columns]
        share["pct_woody"] = share[[f"pct_{c}" for c in WOODY if f"pct_{c}" in share.columns]].sum(axis=1)
        res.append(share.reset_index().rename(columns={"index": idc}))
    return res, layer, name_col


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

    zsl, esl = slope_tiles([(zs, "zid"), (edb, "edb")])
    zs = zs.merge(zsl, on="zid")
    edb = edb.merge(esl, on="edb")
    out("- Slope done")

    (zc, ec), layer, name_col = lcdb_cover([(zs, "zid"), (edb, "edb")])
    zs = zs.merge(zc, on="zid", how="left")
    edb = edb.merge(ec, on="edb", how="left")
    out("- Land cover done")

    os.makedirs(OUT, exist_ok=True)
    pct = sorted(c for c in zs.columns if c.startswith("pct_") and "slope" not in c)
    keep = ["edb", "name", "area_km2", "slope_mean_deg", "pct_slope_over_15", "pct_slope_over_25"] + pct
    zs[[c for c in keep if c in zs.columns]].round(2).sort_values(["edb", "name"]).to_csv(
        os.path.join(OUT, "zone_substation_drivers.csv"), index=False)
    edb[[c for c in keep if c != "name" and c in edb.columns]].round(2).sort_values("edb").to_csv(
        os.path.join(OUT, "edb_drivers.csv"), index=False)
    today = dt.date.today().isoformat()
    with open(os.path.join(OUT, "manifest.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["input", "source", "detail", "built"])
        w.writerow(["slope", DEM_COLLECTION, f"LINZ Contour-Interpolated 8m DEM read at {8 * SCALE} m; slope in degrees", today])
        w.writerow(["land_cover", f"{LRIS} layer {layer['id']}", f"{layer['title']}; field {name_col}", today])
        w.writerow(["supply_areas", os.path.basename(gp), "ComCom ID geospatial, substation_polygon", today])
    t = edb.set_index("edb")
    if "The Lines Company" in t.index:
        r = t.loc["The Lines Company"]
        out(f"- TLC: mean slope {r.slope_mean_deg:.1f}°, {r.pct_slope_over_15:.0f}% over 15°, woody cover {r.get('pct_woody', float('nan')):.0f}%")
    finish(True)


if __name__ == "__main__":
    main()
