"""Build the data file behind the EDB opex benchmarking dashboard.

Usage: python build_dashboard_opex.py <EDB_ID_Full_*.parquet> <edb_metrics_wide.csv> <outdir>

Run build_metrics.py first and pass its rebuilt edb_metrics_wide.csv. Writes:
  edb_opex_id.csv      Schedule 6b(i) opex by category ($000 nominal) and the Schedule 1 denominators
                       (average ICPs, circuit km for supply, GWh delivered to ICPs, demand on system for
                       supply to consumers' connection points (MW), EDB-owned distribution transformer
                       capacity (MVA)) plus ICP density, every EDB and year from 2013.
  id_cpi4.csv          CPI4 (March quarter CPI) from Schedule 4(iii), by year, for the dashboard's real dollars.
Year-end disclosures, network = All, latest disclosure used where a year is restated (as build_metrics.py).
Amalgamated EDBs are kept as their separate disclosing entities (Network Tasman and Nelson Electricity).
"""
import sys, duckdb, pandas as pd

src, metrics, out = sys.argv[1], sys.argv[2], sys.argv[3]
w = pd.read_csv(metrics)
w = w[w.edb != "Network Tasman (incl. Nelson)"]
cols = {"opex": "opex_total", "opex_network": "opex_network", "opex_nonnetwork": "opex_nonnetwork",
        "opex_sie": "opex_sie", "opex_veg": "opex_veg", "opex_rcmi": "opex_rcmi", "opex_arr": "opex_arr",
        "opex_sons": "opex_sons", "opex_bs": "opex_bs", "icps_avg": "icps", "circuit_km": "circuit_km",
        "energy_gwh": "energy_gwh"}
d = w[["edb", "yr"] + list(cols)].rename(columns=cols)

con = duckdb.connect()
con.execute(f"create table id as select * from read_parquet('{src}') where source='Year end' and network='All'")
def line(section, desc, name):
    q = """select edb, coalesce(obs_yr, disc_yr) yr, disc_yr, value from id
           where section like $s || '%' and description = $d and value is not null"""
    x = con.execute(q, {"s": section, "d": desc}).df().sort_values(["edb", "yr", "disc_yr"])
    return x.groupby(["edb", "yr"]).value.last().rename(name).reset_index()
d = d.merge(line("9e(ii)", "Demand on system for supply to consumers' connection points", "demand_mw"), on=["edb", "yr"], how="left")
d = d.merge(line("9e(iii)", "Distribution transformer capacity (EDB owned)", "dist_tx_mva"), on=["edb", "yr"], how="left")
d["yr"] = d.yr.astype(int)
d = d[d.yr >= 2013].dropna(subset=["opex_total"])
d["icp_density"] = (d.icps / d.circuit_km).round(3)
d.insert(0, "key", d.edb + "|" + d.yr.astype(str))
num = d.select_dtypes("number").columns.drop("yr")
d[num] = d[num].round(4)
d.sort_values(["edb", "yr"]).to_csv(f"{out}/edb_opex_id.csv", index=False)

# CPI4: one value per disclosure year (the same for every EDB). Take the most common value and count
# disagreements. Note the Stats NZ base change: DY2013-DY2017 are on the old base (June 2006 = 1000),
# DY2018 on are on June 2017 = 1000, so chain across the break before using them as one series.
c = con.execute("""select disc_yr yr, value from id where section like '4(iii)%' and description = 'CPI4'
                   and value is not null""").df()
agg = c.groupby("yr").value.agg(lambda s: s.round(0).mode().iloc[0]).rename("cpi4_mar").reset_index()
agg["n_edbs_differing"] = c.groupby("yr").value.agg(lambda s: int((s.round(0) != s.round(0).mode().iloc[0]).sum())).values
agg["yr"] = agg.yr.astype(int)
agg.to_csv(f"{out}/id_cpi4.csv", index=False)
print(d.groupby("yr").edb.nunique().to_string()); print(agg.tail(6).to_string())
