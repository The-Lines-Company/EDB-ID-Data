"""DPP4 progress: each non-exempt EDB's disclosed results against its DPP4 allowances and quality settings.

Inputs: dpp/dpp4_allowances.csv, dpp/dpp4_quality.csv (from the determination) and edb_metrics_wide.csv
(information disclosure). Output: dpp/dpp4_progress.csv, one row per EDB and disclosed DPP4 year.

Caveats written into the output:
- Opex and commissioned assets are compared with the determination's nominal forecasts. The IRIS
  restates those for actual CPI; that adjustment is not made here.
- Reliability: assessed SAIDI/SAIFI (major events capped, as the standards measure them) come from each EDB's
  annual compliance statement (dpp/dpp4_compliance.csv) where held; raw disclosed Class C and Class B
  SAIDI/SAIFI are kept alongside.
"""
import pandas as pd
from pathlib import Path

D = Path(__file__).parent
al = pd.read_csv(D / "dpp4_allowances.csv")
q = pd.read_csv(D / "dpp4_quality.csv")
m = pd.read_csv(D.parent / "edb_metrics_wide.csv")
m = m.rename(columns={"edb": "edb_id_name", "yr": "ry"})[["edb_id_name", "ry", "opex", "assets_commissioned", "saidi_b", "saidi_c", "saifi_b", "saifi_c"]]
x = al.merge(m, on=["edb_id_name", "ry"], how="inner").merge(q, on="edb_id_name", suffixes=("", "_q"))
x = x[x.forecast_opex_nominal_000.notna() & x.opex.notna()]
c = pd.read_csv(D / "dpp4_compliance.csv")
c = c[c.regime == "DPP4"][["edb_id_name", "ry", "unplanned_saidi_assessed", "unplanned_saifi_assessed", "planned_saidi_assessed",
                           "planned_saifi_assessed", "quality_incentive_adj_000", "actual_allowable_revenue_000", "actual_revenue_000", "washup_accrual_000"]]
x = x.merge(c, on=["edb_id_name", "ry"], how="left")
out = pd.DataFrame({
    "edb_id_name": x.edb_id_name, "ry": x.ry,
    "opex_actual_000": x.opex.round(0), "opex_allowance_000": x.forecast_opex_nominal_000,
    "opex_vs_allowance_pct": ((x.opex / x.forecast_opex_nominal_000 - 1) * 100).round(1),
    "commissioned_actual_000": x.assets_commissioned.round(0), "commissioned_allowance_000": x.forecast_vca_nominal_000,
    "commissioned_vs_allowance_pct": ((x.assets_commissioned / x.forecast_vca_nominal_000 - 1) * 100).round(1),
    "saidi_c_raw": x.saidi_c.round(1), "unplanned_saidi_target": x.unplanned_saidi_target, "unplanned_saidi_limit": x.unplanned_saidi_limit,
    "saidi_c_raw_vs_limit_pct": ((x.saidi_c / x.unplanned_saidi_limit - 1) * 100).round(0),
    "saifi_c_raw": x.saifi_c.round(3), "unplanned_saifi_limit": x.unplanned_saifi_limit,
    "saidi_b_raw": x.saidi_b.round(1), "planned_saidi_target": x.planned_saidi_target,
    "planned_saidi_annual_share_of_5yr_limit": (x.planned_saidi_accum_limit_5yr / 5).round(1),
    "unplanned_saidi_assessed": x.unplanned_saidi_assessed, "unplanned_saidi_assessed_vs_limit_pct": ((x.unplanned_saidi_assessed / x.unplanned_saidi_limit - 1) * 100).round(1),
    "unplanned_saifi_assessed": x.unplanned_saifi_assessed, "unplanned_saifi_assessed_vs_limit_pct": ((x.unplanned_saifi_assessed / x.unplanned_saifi_limit - 1) * 100).round(1),
    "planned_saidi_assessed": x.planned_saidi_assessed, "planned_saifi_assessed": x.planned_saifi_assessed,
    "quality_incentive_adj_000": x.quality_incentive_adj_000,
    "actual_allowable_revenue_000": x.actual_allowable_revenue_000, "actual_revenue_000": x.actual_revenue_000,
    "revenue_under_allowable_pct": ((x.actual_revenue_000 / x.actual_allowable_revenue_000 - 1) * 100).round(1),
    "washup_accrual_000": x.washup_accrual_000,
    "note": "Assessed SAIDI/SAIFI from annual compliance statements where held; raw disclosed SAIDI/SAIFI, not the assessed values (major events not capped); opex and VCA allowances nominal, not CPI-adjusted",
})
out.sort_values(["ry", "edb_id_name"]).to_csv(D / "dpp4_progress.csv", index=False, lineterminator="\r\n")
print(out.to_string(index=False))
