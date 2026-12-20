"""Build community and socioeconomic measures by EDB from the 2023 Census (SA1)
and NZDep2023, using the SA1-to-EDB concordance in this folder.

Usage (from the nz-edb-comparison root):
    python community/network/build_edb_measures.py

Reads:
- community/network/sa1_2023_to_edb.csv (each SA1 assigned whole to one EDB)
- community/census2023/*.parquet
- community/nzdep/NZDep2023_SA1.txt (University of Otago; Atkinson, Salmond, Crampton 2024)
- community/census2023/geographic_areas_2023.parquet (SA1 to council)

Writes:
- community/network/edb_community_measures.csv: one row per EDB plus an
  "NZ (all EDBs)" row
- community/council_community_measures.csv: the same measures by district
  council (all SA1s in each council), plus a New Zealand row
- community/network/edb_council_community_measures.csv: by network and council together
- community/network/edb_community_measures_definitions.csv: definition, census
  variable, base population and caveat for every column

Conventions: Stats NZ's -999 (suppressed) values are treated as missing.
Percentages use the "total stated" count as the base (non-responses excluded).
Medians are rebuilt from band counts by linear interpolation, because SA1
medians cannot be averaged.
"""

import os
import sys

import pandas as pd

ID = "."
CEN = os.path.join(ID, "community", "census2023")
OUT = os.path.join("community", "network")
COUNCIL_OUT = "community"
NZDEP = os.path.join("community", "nzdep", "NZDep2023_SA1.txt")


def num(s):
    s = pd.to_numeric(s, errors="coerce")
    return s.where(s >= 0)


def load(name, cols):
    d = pd.read_parquet(os.path.join(CEN, f"{name}.parquet"))
    out = pd.DataFrame({"sa1": d["SA12023_V1_00"].astype(str)})
    for k, v in cols.items():
        out[k] = num(d[v])
    return out


dw = load("dwellings_sa1", {
    "dw_total": "VAR_3_59", "dw_occupied": "VAR_3_54", "dw_away": "VAR_3_56", "dw_empty": "VAR_3_57",
    "damp_always": "VAR_3_29", "damp_stated": "VAR_3_34",
    "mould_always": "VAR_3_41", "mould_sometimes": "VAR_3_42", "mould_stated": "VAR_3_46",
    "fuel_gas": "VAR_3_113", "fuel_stated": "VAR_3_122",
    "heat_none": "VAR_3_135", "heat_pump": "VAR_3_136", "heat_wood": "VAR_3_140", "heat_stated": "VAR_3_146",
})
# 2018 dwelling total on 2023 SA1 boundaries (occupancy status, Total, 2018)
lk = pd.read_csv(os.path.join(CEN, "lookups",
                              "2023_census_totals_by_topic_for_dwellings_by_sa1_lookup_table.csv"))
col18 = lk[(lk.Variable1 == "Dwelling occupancy status") & (lk.Year == 2018)
           & (lk.Variable1_category == "Total")].Column_name.iloc[0]
dw["dw_total_2018"] = num(pd.read_parquet(os.path.join(CEN, "dwellings_sa1.parquet"))[col18])

hh = load("households_sa1", {
    "hh_total": "VAR_4_3",
    "ten_own": "VAR_4_184", "ten_notown": "VAR_4_185", "ten_trust": "VAR_4_186", "ten_stated": "VAR_4_189",
    "rented_total": "VAR_4_170", "ll_council": "VAR_4_164", "ll_ko": "VAR_4_165", "ll_chp": "VAR_4_167",
    "ll_stated": "VAR_4_171",
    "rent_u200": "VAR_4_250", "rent_200": "VAR_4_251", "rent_300": "VAR_4_252", "rent_400": "VAR_4_253",
    "rent_500": "VAR_4_254", "rent_600": "VAR_4_255", "rent_700": "VAR_4_256", "rent_800": "VAR_4_257",
    "inc_20": "VAR_4_214", "inc_30": "VAR_4_215", "inc_50": "VAR_4_216", "inc_70": "VAR_4_217",
    "inc_100": "VAR_4_218", "inc_150": "VAR_4_219", "inc_200": "VAR_4_220", "inc_200p": "VAR_4_221",
    "inc_stated": "VAR_4_224",
})
ind = load("individuals_sa1_part1", {"pop": "VAR_1_3", "age65": "VAR_1_83", "age_total": "VAR_1_84"})

conc = pd.read_csv(os.path.join(OUT, "sa1_2023_to_edb.csv"), dtype={"sa1": str})[["sa1", "edb", "flag"]]
geo = pd.read_parquet(os.path.join(CEN, "geographic_areas_2023.parquet"), columns=["SA12023_code", "TA2023_name"])
geo = geo.drop_duplicates().rename(columns={"SA12023_code": "sa1", "TA2023_name": "council"})
geo["sa1"] = geo["sa1"].astype(str)
assert not geo.sa1.duplicated().any(), "an SA1 maps to more than one council"
d = conc.merge(geo, on="sa1", how="left").merge(dw, on="sa1").merge(hh, on="sa1").merge(ind, on="sa1")

have_nzdep = os.path.exists(NZDEP)
if have_nzdep:
    z = pd.read_csv(NZDEP, sep=None, engine="python")
    zc = {c.lower(): c for c in z.columns}
    sa1c = next(zc[k] for k in zc if k.startswith("sa12023"))
    dec = next(zc[k] for k in zc if k.startswith("nzdep2023") and "score" not in k)
    sco = next(zc[k] for k in zc if "score" in k)
    pc = next((zc[k] for k in zc if "pop" in k), None)
    z = pd.DataFrame({"sa1": z[sa1c].astype(str), "nzdep_decile": num(z[dec]),
                      "nzdep_score": num(z[sco]),
                      "nzdep_pop": num(z[pc]) if pc else None})
    d = d.merge(z, on="sa1", how="left")
    if d["nzdep_pop"].isna().all():
        d["nzdep_pop"] = d["pop"]


def interp_median(bands):
    """bands: list of (low, high, count). Linear interpolation within the median band."""
    tot = sum(n for _, _, n in bands)
    if not tot:
        return None
    half, cum = tot / 2, 0
    for lo, hi, n in bands:
        if n and cum + n >= half:
            return lo + (half - cum) / n * (hi - lo)
        cum += n
    return None


def measures(x):
    s = x.sum(numeric_only=True)
    pct = lambda a, b: 100 * a / b if b else None
    r = {
        "sa1s": len(x),
        "population": s["pop"],
        "households": s.hh_total,
        "dwellings": s.dw_total,
        "pct_age_65_plus": pct(s.age65, s.age_total),
        "pct_owner_occupied": pct(s.ten_own + s.ten_trust, s.ten_stated),
        "pct_rented": pct(s.rented_total, s.ten_stated),
        "pct_rent_free_or_provided": pct(s.ten_notown - s.rented_total, s.ten_stated),
        "pct_renters_social_landlord": pct(s.ll_council + s.ll_ko + s.ll_chp, s.ll_stated),
        "median_weekly_rent": interp_median([
            (0, 200, s.rent_u200), (200, 300, s.rent_200), (300, 400, s.rent_300), (400, 500, s.rent_400),
            (500, 600, s.rent_500), (600, 700, s.rent_600), (700, 800, s.rent_700), (800, 1000, s.rent_800)]),
        "pct_renters_under_300": pct(s.rent_u200 + s.rent_200, sum(s[c] for c in [
            "rent_u200", "rent_200", "rent_300", "rent_400", "rent_500", "rent_600", "rent_700", "rent_800"])),
        "pct_heat_pump": pct(s.heat_pump, s.heat_stated),
        "pct_wood_burner": pct(s.heat_wood, s.heat_stated),
        "pct_gas_fuel": pct(s.fuel_gas, s.fuel_stated),
        "pct_no_heating": pct(s.heat_none, s.heat_stated),
        "pct_always_damp": pct(s.damp_always, s.damp_stated),
        "pct_mould_over_a4": pct(s.mould_always + s.mould_sometimes, s.mould_stated),
        "median_household_income": interp_median([
            (0, 20000, s.inc_20), (20000, 30000, s.inc_30), (30000, 50000, s.inc_50), (50000, 70000, s.inc_70),
            (70000, 100000, s.inc_100), (100000, 150000, s.inc_150), (150000, 200000, s.inc_200),
            (200000, 300000, s.inc_200p)]),
        "pct_households_income_30k_or_less": pct(s.inc_20 + s.inc_30, s.inc_stated),
        "pct_unoccupied": pct(s.dw_away + s.dw_empty, s.dw_total),
        "pct_empty": pct(s.dw_empty, s.dw_total),
        "dwelling_growth_2018_2023_pct": pct(s.dw_total - s.dw_total_2018, s.dw_total_2018),
        "pct_dwellings_in_split_sa1s": pct(x.loc[x.flag == "split", "dw_total"].sum(), s.dw_total),
    }
    if have_nzdep:
        z = x.dropna(subset=["nzdep_decile"])
        w = z["nzdep_pop"].fillna(0)
        r["pct_population_nzdep_9_10"] = pct(w[z.nzdep_decile >= 9].sum(), w.sum())
        r["nzdep_mean_score"] = (z.nzdep_score * w).sum() / w.sum() if w.sum() else None
    return pd.Series(r)


a = d[d.edb.notna()]
res = a.groupby("edb").apply(measures, include_groups=False)
res.loc["NZ (all EDBs)"] = measures(a)
res = res.round(1)
res.index.name = "edb"
res.to_csv(os.path.join(OUT, "edb_community_measures.csv"))

# By district council (all SA1s in the council, whichever network serves them)
cd = d[d.council.notna() & (d.council != "Area Outside Territorial Authority")]
cres = cd.groupby("council").apply(measures, include_groups=False)
cres.loc["New Zealand"] = measures(d[d.council.notna()])
cres = cres.drop(columns=["pct_dwellings_in_split_sa1s"]).round(1)
cres.index.name = "council"
cres.to_csv(os.path.join(COUNCIL_OUT, "council_community_measures.csv"))

# By network and council together
ec = a[a.council.notna()]  # keep "Area Outside Territorial Authority" so slices add up to network totals
eres = ec.groupby(["edb", "council"]).apply(measures, include_groups=False).round(1)
eres = eres[(eres[["population", "households", "dwellings"]].fillna(0) > 0).any(axis=1)]
# Percentages and medians on fewer than 20 households are mostly rounding noise: leave them blank
small = eres.households.fillna(0) < 20
eres.loc[small, [c for c in eres.columns if c not in ("sa1s", "population", "households", "dwellings")]] = None
eres.to_csv(os.path.join(OUT, "edb_council_community_measures.csv"))

DEFS = [
    ("sa1s", "Count of 2023 SA1s assigned to the EDB", "", "", "SA1s assigned whole to the EDB covering most of their area (ENA boundaries)"),
    ("population", "Census usually resident population, 2023", "VAR_1_3", "Usually resident population", "People counted where they usually live, not where they were on census night"),
    ("households", "Households in occupied private dwellings, 2023", "VAR_4_3", "Households", ""),
    ("dwellings", "All dwellings (occupied, unoccupied, under construction), 2023", "VAR_3_59", "Dwellings", ""),
    ("pct_age_65_plus", "Usual residents aged 65 and over", "VAR_1_83 / VAR_1_84", "Usually resident population", ""),
    ("pct_owner_occupied", "Households whose dwelling is owned or partly owned, or held in a family trust", "(VAR_4_184 + VAR_4_186) / VAR_4_189", "Households in occupied private dwellings, stated", "Unoccupied dwellings (eg holiday homes) are not included"),
    ("pct_rented", "Households in rented dwellings", "VAR_4_170 / VAR_4_189", "Households in occupied private dwellings, stated", "Rented count taken from the sector of landlord total"),
    ("pct_rent_free_or_provided", "Households not owning and not paying rent (eg employer-provided or family housing)", "(VAR_4_185 - VAR_4_170) / VAR_4_189", "Households in occupied private dwellings, stated", "Derived by subtraction; random rounding makes small values noisy"),
    ("pct_renters_social_landlord", "Renting households whose landlord is Kāinga Ora, a council or a community housing provider", "(VAR_4_164 + VAR_4_165 + VAR_4_167) / VAR_4_171", "Households in rented dwellings, stated", "Iwi and Māori land trust landlords are not counted as social here"),
    ("median_weekly_rent", "Median weekly rent ($), rebuilt from rent bands", "VAR_4_250 to VAR_4_257", "Households in rented dwellings, stated", "Interpolated within $100 bands; treat as about plus or minus $10"),
    ("pct_renters_under_300", "Renting households paying under $300 a week", "(VAR_4_250 + VAR_4_251) / sum of bands", "Households in rented dwellings, stated", ""),
    ("pct_heat_pump", "Dwellings using a heat pump (any use)", "VAR_3_136 / VAR_3_146", "Occupied private dwellings, stated", "Multiple answers allowed; shows use, not main heat source"),
    ("pct_wood_burner", "Dwellings using a wood burner (any use)", "VAR_3_140 / VAR_3_146", "Occupied private dwellings, stated", "Multiple answers allowed"),
    ("pct_gas_fuel", "Dwellings using gas (reticulated or bottled) to heat", "VAR_3_113 / VAR_3_122", "Occupied private dwellings, stated", "Cannot separate reticulated gas from LPG"),
    ("pct_no_heating", "Dwellings using no heating", "VAR_3_135 / VAR_3_146", "Occupied private dwellings, stated", ""),
    ("pct_always_damp", "Dwellings always damp", "VAR_3_29 / VAR_3_34", "Occupied private dwellings, stated", "Self-reported"),
    ("pct_mould_over_a4", "Dwellings with mould larger than A4 always or sometimes", "(VAR_3_41 + VAR_3_42) / VAR_3_46", "Occupied private dwellings, stated", "Self-reported"),
    ("median_household_income", "Median total household income before tax ($), rebuilt from income bands", "VAR_4_214 to VAR_4_221", "Households in occupied private dwellings, stated", "Not adjusted for household size; top band capped at $300,000 for interpolation"),
    ("pct_households_income_30k_or_less", "Households with total income of $30,000 or less", "(VAR_4_214 + VAR_4_215) / VAR_4_224", "Households in occupied private dwellings, stated", "Not adjusted for household size"),
    ("pct_unoccupied", "Dwellings unoccupied on census night (residents away plus empty)", "(VAR_3_56 + VAR_3_57) / VAR_3_59", "Dwellings", "Stats NZ rates occupancy data moderate quality"),
    ("pct_empty", "Dwellings with no usual residents (holiday homes, for sale or rent, under repair)", "VAR_3_57 / VAR_3_59", "Dwellings", "Holiday-home proxy; split between empty and residents away is noisy"),
    ("dwelling_growth_2018_2023_pct", "Change in total dwellings, 2018 to 2023 Census, on 2023 SA1 boundaries", "VAR_3_59 (2023 vs 2018)", "Dwellings", ""),
    ("pct_dwellings_in_split_sa1s", "Data quality: dwellings in SA1s that straddle an EDB boundary", "", "Dwellings", "Higher values mean more boundary uncertainty in all measures"),
    ("pct_population_nzdep_9_10", "Usual residents living in NZDep2023 decile 9 or 10 SA1s", "NZDep2023 (University of Otago)", "Usually resident population", "Relative index: about 20% nationally by design; describes areas, not households"),
    ("nzdep_mean_score", "Population-weighted mean NZDep2023 score", "NZDep2023 (University of Otago)", "Usually resident population", "Score scaled to mean 1000, SD 100 nationally"),
]
pd.DataFrame(DEFS, columns=["column", "definition", "census_variables", "base", "caveat"]).to_csv(
    os.path.join(OUT, "edb_community_measures_definitions.csv"), index=False)
print(res.loc[["The Lines Company", "NZ (all EDBs)"]].T.to_string())
print(eres.loc["The Lines Company"][["households", "dwellings", "pct_empty", "pct_population_nzdep_9_10", "median_household_income"]].to_string() if have_nzdep else "")
print("NZDep included:", have_nzdep)
