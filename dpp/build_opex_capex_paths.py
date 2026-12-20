"""Opex and commissioned assets for each non-exempt EDB, disclosed history and DPP4 allowance path, nominal and
constant 2024 dollars on the DPP4 escalators (price_indices/dpp4_inflators.csv).

Actuals: information disclosure (edb_metrics_wide.csv), deflated with the escalators rebuilt from outturn
Stats NZ indices (opex: 60% LCI + 40% PPI + 0.3% pa; commissioned assets: All-Groups CGPI + 0.8% pa).
Allowances: DPP4 forecast opex and value of commissioned assets (nominal). Opex allowances are deflated with
ComCom's own opex index and commissioned-asset allowances with its capex index (DPP4 Input cost inflators model),
which returns ComCom's constant 2024 allowances.
Output: dpp/opex_capex_paths.csv
"""
import pandas as pd
from pathlib import Path

D = Path(__file__).parent
inf = pd.read_csv(D.parent / "price_indices" / "dpp4_inflators.csv").set_index("ry")
edbs = pd.read_csv(D / "dpp4_edbs.csv").edb_id_name.unique()
m = pd.read_csv(D.parent / "edb_metrics_wide.csv").rename(columns={"edb": "edb_id_name", "yr": "ry"})
m = m[m.edb_id_name.isin(edbs)][["edb_id_name", "ry", "opex", "assets_commissioned"]]
al = pd.read_csv(D / "dpp4_allowances.csv")[["edb_id_name", "ry", "forecast_opex_nominal_000", "forecast_vca_nominal_000"]]
x = m.merge(al, on=["edb_id_name", "ry"], how="outer")
x = x[x.ry >= 2013]
out = pd.DataFrame({
    "edb_id_name": x.edb_id_name, "ry": x.ry.astype(int),
    "opex_000": x.opex.round(0), "opex_2024_000": (x.opex / x.ry.map(inf.opex_index_actual)).round(0),
    "opex_allowance_000": x.forecast_opex_nominal_000, "opex_allowance_2024_000": (x.forecast_opex_nominal_000 / x.ry.map(inf.opex_index_decision)).round(0),
    "commissioned_000": x.assets_commissioned.round(0), "commissioned_2024_000": (x.assets_commissioned / x.ry.map(inf.capex_index_actual)).round(0),
    "commissioned_allowance_000": x.forecast_vca_nominal_000, "commissioned_allowance_2024_000": (x.forecast_vca_nominal_000 / x.ry.map(inf.capex_index_decision)).round(0),
})
out.sort_values(["edb_id_name", "ry"]).to_csv(D / "opex_capex_paths.csv", index=False, lineterminator="\r\n")
print(out[out.edb_id_name == "The Lines Company"].to_string(index=False))
