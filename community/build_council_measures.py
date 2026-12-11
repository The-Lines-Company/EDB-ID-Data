"""Build community and socioeconomic measures by district council from the 2023
Census (SA1), using Stats NZ's Geographic Areas Table 2023 to place each SA1 in
its council. Public data only: no network boundaries and no NZDep.

Usage (from the EDB-ID-Data root):
    python community/build_council_measures.py

Writes community/council_community_measures.csv (one row per district council
plus a New Zealand row). Definitions match the network measures built in the
private EDB-Licensed-Data repo. Stats NZ's -999 (suppressed) values are treated
as missing, percentages use "total stated" bases, and medians are rebuilt from
band counts by linear interpolation.
Source: Stats NZ 2023 Census, CC BY 4.0.
"""

import os

import pandas as pd

CEN = os.path.join("community", "census2023")
OUT = "community"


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

geo = pd.read_parquet(os.path.join(CEN, "geographic_areas_2023.parquet"), columns=["SA12023_code", "TA2023_name"])
geo = geo.drop_duplicates().rename(columns={"SA12023_code": "sa1", "TA2023_name": "council"})
geo["sa1"] = geo["sa1"].astype(str)
assert not geo.sa1.duplicated().any(), "an SA1 maps to more than one council"
d = geo.merge(dw, on="sa1").merge(hh, on="sa1").merge(ind, on="sa1")
d["flag"] = None
have_nzdep = False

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


cd = d[d.council != "Area Outside Territorial Authority"]
cres = cd.groupby("council").apply(measures, include_groups=False)
cres.loc["New Zealand"] = measures(d)
cres = cres.drop(columns=["pct_dwellings_in_split_sa1s"]).round(1)
cres.index.name = "council"
cres.to_csv(os.path.join(OUT, "council_community_measures.csv"))
print(cres.loc[["Waitomo District", "Ruapehu District", "New Zealand"]].T.to_string())
