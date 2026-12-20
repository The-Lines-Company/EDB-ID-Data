"""Indicative GDP for each EDB's area, apportioning MBIE district GDP by the
share of each district's usual residents (2023 Census) that live in the EDB.

Usage (from the nz-edb-comparison root):
    python community/network/build_edb_gdp_estimate.py
Reads community/network/edb_council_community_measures.csv,
community/council_community_measures.csv and community/council_gdp.csv.
Writes community/network/edb_gdp_estimate.csv (one row per EDB) and
community/network/edb_council_gdp_estimate.csv (each EDB-council slice).

Caveat: residents are a rough proxy for where output is produced. It overstates
GDP where an EDB serves the quieter part of a district (eg TLC's share of
Taupō) and understates it where large employers or generation sit in the EDB.
Derived from ENA boundaries (CC BY-ND 4.0, published with ENA's agreement).
"""
import os, sys, unicodedata
import pandas as pd

ID = "."
plain = lambda s: unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
ec = pd.read_csv("community/network/edb_council_community_measures.csv")[["edb", "council", "population"]]
cc = pd.read_csv("community/council_community_measures.csv")[["council", "population"]]
g = pd.read_csv(os.path.join(ID, "community", "council_gdp.csv"))
g["key"] = g.council.map(plain)
s = ec.merge(cc, on="council", suffixes=("_edb", "_council"))
s["key"] = s.council.map(plain)
s = s.merge(g[["key", "year", "gdp_m", "gdp_per_capita"]], on="key", how="left")
s["resident_share"] = (s.population_edb / s.population_council).round(4)
s["gdp_m_est"] = (s.resident_share * s.gdp_m).round(1)
s.drop(columns="key").to_csv("community/network/edb_council_gdp_estimate.csv", index=False)
e = s.groupby("edb").agg(year=("year", "max"), population_2023=("population_edb", "sum"), gdp_m_est=("gdp_m_est", "sum"))
e["gdp_per_resident_est"] = (e.gdp_m_est * 1e6 / e.population_2023).round(0)
e.round(1).to_csv("community/network/edb_gdp_estimate.csv")
print(e.loc[["The Lines Company"]].to_string())
