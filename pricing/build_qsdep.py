"""Tidy MBIE's Quarterly Survey of Domestic Electricity Prices (QSDEP) and
cross-check its lines component against our schedule-based lines charges.

Usage (from the nz-edb-comparison root): python pricing/build_qsdep.py
Reads pricing/qsdep/qsdep_*.xlsx and pricing/annual_charge_8000kWh_RY27.csv.
Writes:
- pricing/qsdep_prices.csv: town, date and component (retail, lines,
  energy_other, transmission, distribution) in c/kWh including GST, as published
- pricing/qsdep_town_map.csv: each surveyed town, MBIE's lines company label,
  the ID EDB name and the tariff in our RY27 table it is compared with
- pricing/qsdep_crosscheck_RY27.csv: MBIE's lines component (GST removed, at
  8,000 kWh) against our schedule-based annual lines charge for each town
Notes: MBIE models a 22 kWh/day (8,000 kWh/yr) household on the cheapest
low-user tariff without a fixed term, so it uses low fixed charge tariffs where
they exist; our table uses standard residential tariffs. MBIE's lines component
includes transmission. Areas marked * are billed at GXP level and MBIE's split
is approximate. Source: MBIE QSDEP, CC BY 4.0.
"""
import datetime as dt, glob, os

import openpyxl
import pandas as pd

SRC = sorted(glob.glob(os.path.join("pricing", "qsdep", "qsdep_*.xlsx")))[-1]
GST = 1.15
BLOCKS = {"Retail (c/kWh)": "retail", "Lines Component (c/kWh)": "lines",
          "Energy and Other Comp (c/kWh)*": "energy_other", "Transmission Component (c/kWh)": "transmission",
          "Distribution Component (c/kWh)": "distribution"}
# Town -> (ID EDB name, tariff_id in annual_charge_8000kWh_RY27.csv)
TOWNS = {
    "Kerikeri": ("Top Energy", "topenergy"), "Whangarei": ("Northpower", "northpower"),
    "Auckland North Shore": ("Vector Lines", "vector-nth"), "Auckland Central": ("Vector Lines", "vector-akl"),
    "Pukekohe": ("Counties Energy", "counties"), "Tauranga": ("Powerco", "pco-tauranga"),
    "Hamilton": ("WEL Networks", "wel"), "Thames": ("Powerco", "pco-valley"), "Cambridge": ("Waipa Networks", "waipa"),
    "Whakatane": ("Horizon Networks", "horizon"), "Rotorua": ("Unison Networks", "unison-rt"),
    "Taupo": ("Unison Networks", "unison-rt"), "Gisborne": ("Firstlight Network", "firstlight"),
    "New Plymouth": ("Powerco", "pco-west-a"), "Otorohanga": ("The Lines Company", "tlc-n-high"),
    "Taumaranui": ("The Lines Company", "tlc-s-high"), "Napier": ("Unison Networks", "unison-hb"),
    "Hawera": ("Powerco", "pco-west-b"), "Waipukurau": ("Centralines", "centralines"),
    "Whanganui": ("Powerco", "pco-west-a"), "Dannevirke": ("Scanpower", "scanpower"),
    "Masterton": ("Powerco", "pco-west-b"), "Palmerston North": ("Powerco", "pco-west-a"),
    "Paraparaumu": ("Electra", "electra"), "Wellington City": ("Wellington Electricity", "well"),
    "Nelson": ("Network Tasman", "ntnelson"), "Richmond": ("Network Tasman", "ntasman"),
    "Blenhiem": ("Marlborough Lines", "marlborough"), "Westport": ("Buller Electricity", "buller"),
    "Greymouth": ("Westpower", "westpower"), "Rangiora": ("MainPower NZ", "mainpower"),
    "Kaiapoi": ("MainPower NZ", "mainpower"), "Christchurch": ("Orion NZ", "orion"),
    "Ashburton": ("EA Networks", "eanetworks"), "Timaru": ("Alpine Energy", "alpine-lca"),
    "Oamaru": ("Network Waitaki", "waitaki"), "Dunedin": ("Aurora Energy", "aurora-dun"),
    "Queenstown": ("Aurora Energy", "aurora-qtn"), "Cromwell": ("Aurora Energy", "aurora-cen"),
    "Balclutha": ("OtagoNet", "otagonet"), "Winton": ("The Power Company", "tpcl-urban"),
    "Invercargill": ("Electricity Invercargill", "eil"),
}
TOWN_NAMES = {"Taumaranui": "Taumarunui", "Blenhiem": "Blenheim"}  # MBIE spellings

wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)

# 1. Long price table from RawData (five stacked blocks with a date header row each)
rows, comp, dates = [], None, None
for r in wb["RawData"].iter_rows(values_only=True):
    if r[0] in BLOCKS:
        comp, dates = BLOCKS[r[0]], [d.date() if isinstance(d, dt.datetime) else None for d in r[1:]]
        continue
    if comp and r[0]:
        for d, v in zip(dates, r[1:]):
            if d and isinstance(v, (int, float)):
                rows.append((TOWN_NAMES.get(r[0], r[0]), d.isoformat(), comp, round(float(v), 4)))
prices = pd.DataFrame(rows, columns=["town", "date", "component", "c_per_kwh_incl_gst"])
prices.loc[prices.c_per_kwh_incl_gst == 0, "c_per_kwh_incl_gst"] = None  # MBIE uses 0 before a town was surveyed
prices.to_csv(os.path.join("pricing", "qsdep_prices.csv"), index=False)

# 2. Town map from the summary report (Location, Lines Company, optional * for GXP billing)
labels = {}
for r in wb["QSDEP_Summary_Report"].iter_rows(values_only=True):
    v = [x for x in r if x is not None]
    if len(v) >= 3 and v[0] == "*" and isinstance(v[1], str) and isinstance(v[2], str):
        labels[v[1].strip()] = (v[2].strip(), True)
    elif len(v) >= 3 and isinstance(v[0], str) and isinstance(v[1], str) and v[0].strip() in TOWNS:
        labels[v[0].strip()] = (v[1].strip(), False)
missing = sorted(set(TOWNS) - set(labels))
if missing:
    raise SystemExit(f"towns in TOWNS but not in the summary report: {missing}")
unmapped = sorted(t for t in prices.town.unique() if t != "New Zealand" and
                  t not in {TOWN_NAMES.get(k, k) for k in TOWNS})
if unmapped:
    raise SystemExit(f"surveyed towns with no network mapping: {unmapped}")
tm = pd.DataFrame([(TOWN_NAMES.get(t, t), labels[t][0], e, tid, labels[t][1]) for t, (e, tid) in TOWNS.items()],
                  columns=["town", "qsdep_lines_company", "edb_id_name", "tariff_id", "gxp_billed_approx"])
tm.to_csv(os.path.join("pricing", "qsdep_town_map.csv"), index=False)

# 3. Cross-check: latest survey in RY27 (1 Apr 2026 - 31 Mar 2027) against our RY27 lines charges
ry = prices[(prices.date >= "2026-04-01") & (prices.date <= "2027-03-31") & (prices.component == "lines")]
snap = ry.date.max()
q = ry[ry.date == snap].set_index("town").c_per_kwh_incl_gst
ours = pd.read_csv(os.path.join("pricing", "annual_charge_8000kWh_RY27.csv")).set_index("tariff_id")
cc = tm.copy()
cc["qsdep_date"] = snap
cc["qsdep_lines_c_kwh_excl_gst"] = (cc.town.map(q) / GST).round(2)
cc["qsdep_lines_annual_excl_gst"] = (cc.qsdep_lines_c_kwh_excl_gst * 80).round(0)
cc["schedule_lines_annual_excl_gst"] = cc.tariff_id.map(ours.total_gross).round(0)
cc["gap_pct"] = (100 * (cc.schedule_lines_annual_excl_gst / cc.qsdep_lines_annual_excl_gst - 1)).round(1)
cc.to_csv(os.path.join("pricing", "qsdep_crosscheck_RY27.csv"), index=False)
print(f"{SRC}: {len(prices):,} price rows, {prices.town.nunique()} towns; cross-check at {snap}")
print(cc[["town", "edb_id_name", "gxp_billed_approx", "qsdep_lines_annual_excl_gst", "schedule_lines_annual_excl_gst",
          "gap_pct"]].sort_values("gap_pct").to_string(index=False))
