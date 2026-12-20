"""Summarise MBIE's Modelled Territorial Authority GDP (MTAGDP) by district council.

Usage (from the nz-edb-comparison root): python community/build_council_gdp.py
Writes community/council_gdp.csv: for each territorial authority (and New
Zealand), latest-year total GDP ($m, nominal), population and GDP per capita,
five-year compound annual growth, and industry shares of GDP in the latest year
with an industry split. Source: MBIE MTAGDP (experimental, indicative only),
CC BY 4.0.
"""
import glob, os
import pandas as pd

src = sorted(glob.glob(os.path.join("community", "mtagdp", "mtagdp_release_*.csv")))[-1]
m = pd.read_csv(src)
m = m[m.AreaType.isin(["TA", "NZ"])].copy()
for c in ("gdp", "gdp_per_capita", "Population"):
    m[c] = pd.to_numeric(m[c], errors="coerce")
tot = m[m.RGDP_industry == "Total GDP"].drop_duplicates(["Area", "Year"])
y = int(tot.Year.max())
now = tot[tot.Year == y].set_index("Area")
past = tot[tot.Year == y - 5].set_index("Area")
out = pd.DataFrame({
    "year": y,
    "population": now.Population,
    "gdp_m": now.gdp,
    "gdp_per_capita": now.gdp_per_capita,
    "gdp_cagr_5y_pct": (100 * ((now.gdp / past.gdp.reindex(now.index)) ** (1 / 5) - 1)).round(1),
    "provisional": now.notes.eq("provisional"),
})
ind = m[m.RGDP_industry != "Total GDP"]
iy = int(ind.dropna(subset=["gdp"]).Year.max())
w = ind[ind.Year == iy].pivot_table(index="Area", columns="RGDP_industry", values="gdp", aggfunc="sum")
w = (100 * w.div(w.sum(axis=1), axis=0)).round(1)
w.columns = [f"share_{iy}_" + c.lower().replace(",", "").replace(" ", "_") for c in w.columns]
out = out.join(w)
out.index.name = "council"
out.to_csv(os.path.join("community", "council_gdp.csv"))
print(src, "year", y, "industry year", iy, out.shape)
