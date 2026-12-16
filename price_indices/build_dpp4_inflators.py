"""DPP4 cost escalators, rebuilt from Stats NZ indices, for like-for-like comparison with the DPP4 allowances.

Method (Commerce Commission, DPP4 final decision, 20 November 2024):
- Opex (Attachment C, decision O4.2): 60% all-industries LCI and 40% all-industries PPI, plus 0.3% a year
  for EDB-specific inflation. Allowances are in constant 2024 prices (base year = disclosure year 2024).
  Table C16 gives the forecast escalator ComCom used for 2025-2030: 4.0, 2.7, 2.4, 2.5, 2.5, 2.6%.
- Capex (Attachment B, decisions C3 and C6): All-Groups CGPI plus 0.8% a year, both for restating historical
  capex to constant 2024 dollars and for escalating the forecast. ComCom's CGPI forecast is not published
  in the reasons papers, so there is no decision-basis capex index here yet (needs the DPP4 financial model).

Assumptions to confirm against ComCom's model: indices are averaged over each March year (RY2026 = the four
quarters to March 2026); PPI is PPI inputs, all industries; LCI is all sectors, all salary and wage rates.

Output: price_indices/dpp4_inflators.csv, one row per regulatory year (year to 31 March), 2024 = 1.
- opex_index_actual / capex_index_actual: from outturn indices (with the 0.3% / 0.8% adjustments).
  Divide nominal actual opex or capex by these to get constant 2024 dollars.
- opex_index_base_only / capex_index_base_only: the same without the adjustments, for reference.
- opex_index_decision: actual to 2024, then ComCom's Table C16 escalators. Divide a nominal DPP4 opex
  allowance by this to recover ComCom's constant 2024 allowance.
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

C16 = {2025: 4.0, 2026: 2.7, 2027: 2.4, 2028: 2.5, 2029: 2.5, 2030: 2.6}
out = out.reindex(range(out.index.min(), 2031))
dec = out.opex_index_actual.where(out.index <= 2024)
for ry, e in C16.items():
    dec.loc[ry] = dec.loc[ry - 1] * (1 + e / 100)
out["opex_escalator_decision_pct"] = pd.Series(C16)
out["opex_index_decision"] = dec
for c in [c for c in out if c.endswith(("_actual", "_base_only", "_decision")) and "index" in c]:
    out[c] = out[c].round(5)
out["note"] = "2024 = 1; March-year averages; opex 60% LCI + 40% PPI + 0.3% pa; capex All-Groups CGPI + 0.8% pa; decision opex escalators from DPP4 Attachment C Table C16"
out.index.name = "ry"
out.reset_index().to_csv(D / "dpp4_inflators.csv", index=False, lineterminator="\r\n")
print(out.drop(columns="note").loc[2018:].to_string())
