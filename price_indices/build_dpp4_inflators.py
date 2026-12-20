"""DPP4 cost escalators, for like-for-like comparison with the DPP4 allowances.

Method (Commerce Commission, DPP4 final decision, 20 November 2024; Input cost inflators model):
- Opex: 60% LCI (all sectors combined, all salary and wage rates) and 40% PPI (inputs, all industries),
  plus 0.3% a year. Capex: CGPI (all groups) plus 0.8% a year. Each index is the average of the four quarters
  to March, and 2024 (year to 31 March 2024) = 1. The adjustments apply to historical years as well.
- Decision basis: ComCom's own index values, from the Outputs sheet of its Input cost inflators model
  (price_indices/dpp4_comcom_inflators.csv): Stats NZ actuals to 2024Q2 and NZIER forecasts of 5 September 2024
  after. Dividing a nominal DPP4 opex or commissioned-asset allowance by these returns ComCom's constant 2024
  allowance (checked: TLC RY26 forecast value of commissioned assets / 1.0642 = the model's constant figure).
- Actual basis: the same method on outturn Stats NZ indices (statsnz_quarterly.csv), for restating disclosed
  opex and capex to constant 2024 dollars. Through 2024 it reproduces ComCom's index to within 0.1%.

Output: price_indices/dpp4_inflators.csv, one row per regulatory year (year to 31 March), 2024 = 1.
"""
import pandas as pd
from pathlib import Path

D = Path(__file__).parent
q = pd.read_csv(D / "statsnz_quarterly.csv")
SER = {"lci": "LCI all sectors", "ppi": "PPI inputs", "cgpi": "CGPI all groups", "cpi": "CPI all groups"}
rows = {}
for k, pre in SER.items():
    s = q[q.series.str.startswith(pre)].copy()
    s["y"] = s.period.str[:4].astype(int)
    s["qn"] = s.period.str[-1].astype(int)
    s["ry"] = s.y + (s.qn >= 2).astype(int)          # Q2-Q4 belong to the next March year
    g = s.groupby("ry").value.agg(["mean", "count"])
    rows[k] = g[g["count"] == 4]["mean"]             # complete March years only
a = pd.DataFrame(rows).dropna(subset=["lci", "ppi", "cgpi"])
a = a[a.index >= 2008]
gl, gp, gc = a.lci.pct_change(), a.ppi.pct_change(), a.cgpi.pct_change()

def chain(growth, base=2024):
    idx = (1 + growth.fillna(0)).cumprod()
    return idx / idx.loc[base]

out = pd.DataFrame(index=a.index)
out["lci_mar_yr_avg"], out["ppi_mar_yr_avg"], out["cgpi_mar_yr_avg"], out["cpi_mar_yr_avg"] = a.lci.round(1), a.ppi.round(1), a.cgpi.round(2), a.cpi.round(1)
out["opex_escalator_actual_pct"] = ((0.6 * gl + 0.4 * gp + 0.003) * 100).round(2)
out["opex_index_actual"] = chain(0.6 * gl + 0.4 * gp + 0.003)
out["opex_index_base_only"] = chain(0.6 * gl + 0.4 * gp)
out["capex_escalator_actual_pct"] = ((gc + 0.008) * 100).round(2)
out["capex_index_actual"] = chain(gc + 0.008)
out["capex_index_base_only"] = chain(gc)
out.loc[out.index[0], ["opex_escalator_actual_pct", "capex_escalator_actual_pct"]] = None

cc = pd.read_csv(D / "dpp4_comcom_inflators.csv").set_index("ry")
out = out.reindex(range(out.index.min(), 2031))
out["opex_index_decision"] = cc.opex_index_comcom
out["capex_index_decision"] = cc.capex_index_comcom
out["opex_escalator_decision_pct"] = (cc.opex_index_comcom.pct_change() * 100).round(2)
out["capex_escalator_decision_pct"] = (cc.capex_index_comcom.pct_change() * 100).round(2)
for c in [c for c in out if c.endswith(("_actual", "_base_only", "_decision")) and "index" in c]:
    out[c] = out[c].round(5)
out["note"] = "2024 = 1; March-year averages; opex 60% LCI + 40% PPI + 0.3% pa; capex All-Groups CGPI + 0.8% pa; decision indices from ComCom DPP4 Input cost inflators model"
out.index.name = "ry"
out.reset_index().to_csv(D / "dpp4_inflators.csv", index=False, lineterminator="\r\n")
print(out.drop(columns="note").loc[2018:].to_string())
