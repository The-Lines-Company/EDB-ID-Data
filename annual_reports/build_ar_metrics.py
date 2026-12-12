"""Derive per-ICP and financial measures from annual report figures.

Inputs:  annual_reports/metrics_long.csv (figures read from annual reports, with page references;
         built in the private EDB-Annual-Reports-raw repo, extraction/ar_build.py)
         edb_metrics_wide.csv (ID data: icps_avg, line_rev)
Output:  annual_reports/ar_metrics_wide.csv, one row per network, year and basis.

Per-ICP measures use ID average ICPs for the same disclosure year. For networks whose financial
year ends 30 June (Aurora, Vector, Marlborough Lines) the ID year ending the previous 31 March is
used, which is an approximation.
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "annual_reports"

def main():
    m = pd.read_csv(HERE / "metrics_long.csv")
    w = (m.pivot_table(index=["edb_id_name", "fy", "basis"], columns="metric", values="value", aggfunc="first")
          .reset_index())
    idm = pd.read_csv(ROOT / "edb_metrics_wide.csv")[["edb", "yr", "icps_avg", "line_rev"]]
    idm = idm.rename(columns={"edb": "edb_id_name", "yr": "fy", "icps_avg": "icps_id", "line_rev": "line_rev_id"})
    idm["fy"] = idm["fy"].astype(int)
    w = w.merge(idm, on=["edb_id_name", "fy"], how="left")

    def col(c):
        return w[c] if c in w else pd.Series(float("nan"), index=w.index)

    disc, div, icps = col("discount"), col("dividends_paid"), col("icps_id")
    w["discount_per_icp"] = disc * 1000 / icps
    w["dividends_per_icp"] = div * 1000 / icps
    w["discount_pct_of_lines_rev"] = 100 * disc / (col("line_rev_id") + disc)
    w["net_debt"] = col("borrowings") - col("cash").fillna(0)
    w["gearing_pct"] = 100 * w["net_debt"] / (w["net_debt"] + col("total_equity"))
    w["debt_to_equity"] = col("borrowings") / col("total_equity")
    w["cash_interest_cover"] = (col("opcf") + col("interest_paid")) / col("interest_paid")
    w["ocf_to_net_debt_pct"] = 100 * col("opcf") / w["net_debt"].where(w["net_debt"] > 0)
    w["npat_to_equity_pct"] = 100 * col("npat") / col("total_equity")
    w["equity_to_assets_pct"] = 100 * col("total_equity") / col("total_assets")
    # Community return per ICP: network discounts and rebates for now; trust distributions to
    # consumers are added when the trust reports are read (dividends to the trust are not added,
    # as they fund those distributions).
    w["community_return_per_icp"] = w["discount_per_icp"]

    w = w.sort_values(["edb_id_name", "basis", "fy"])
    w.round(3).to_csv(HERE / "ar_metrics_wide.csv", index=False)
    print(f"{len(w)} rows, {w.edb_id_name.nunique()} networks")

if __name__ == "__main__":
    main()
