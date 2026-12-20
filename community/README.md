# Community and socioeconomic data

Socioeconomic data for comparing the communities EDBs serve (deprivation,
income, tenure, heating, dwelling condition, population).

## council_community_measures.csv

Community and socioeconomic measures for each district council (67 councils
plus a New Zealand row): population, age, tenure, rent, heating, damp and mould,
household income, occupancy, dwelling growth and NZDep2023 (share of people in
deciles 9 and 10, and mean score). Every household in a council is included,
whichever network serves it, so no network boundaries are involved. Built by
`community/network/build_edb_measures.py` alongside the network measures, so
the two use identical definitions.

Sources: Stats NZ 2023 Census (CC BY 4.0); NZDep2023 (see `nzdep/`).

## network/

The same measures by EDB, from each 2023 SA1 assigned to the network covering
most of its area, using ENA's network boundaries (`../geospatial/ena/`).

- `sa1_2023_to_edb.csv`: each SA1's EDB, with a flag (`clean`, `split`,
  `mostly_outside`, `outside_all`), area shares and 2023 Census population,
  households and dwellings. `sa1_2023_edb_shares.csv` has the area in each EDB
  for SA1s that straddle a boundary. Built by `build_sa1_edb.py`.
- `edb_census2023_summary.csv`: totals by EDB.
- `edb_community_measures.csv` (one row per EDB plus an "NZ (all EDBs)" row),
  `edb_council_community_measures.csv` (each network's slice of each council)
  and `edb_community_measures_definitions.csv` (definition, census variables,
  base and caveat for every column). Built by `build_edb_measures.py`.
- `edb_gdp_estimate.csv`, `edb_council_gdp_estimate.csv`: indicative GDP for
  each EDB's area, apportioning MBIE district GDP by the EDB's share of each
  district's usual residents (a rough proxy for where output is produced).
  Built by `build_edb_gdp_estimate.py`.

Run the scripts from the repo root, in that order. Assigning whole SA1s means
networks with many split SA1s (check the flags) carry more uncertainty.

Sources: Electricity Networks Aotearoa network boundaries (CC BY-ND 4.0,
published with ENA's agreement, December 2026; attribute ENA), Stats NZ 2023
Census (CC BY 4.0), NZDep2023 (cited below), MBIE MTAGDP (CC BY 4.0).

## nzdep/

NZDep2023 index of deprivation by SA1 (`NZDep2023_SA1.txt`), downloaded by
hand from the University of Otago (the site refuses automated downloads); the
manifest records the source and SHA-256. Cite as: Atkinson J, Salmond C,
Crampton P (2024). NZDep2023 Index of Deprivation. Wellington: University of
Otago.

## council_gdp.csv and mtagdp/

GDP by district council from MBIE's Modelled Territorial Authority GDP
(`mtagdp/`, fetched monthly by the `MBIE MTAGDP fetch` workflow): latest-year
total GDP ($m, nominal), population, GDP per capita, five-year compound growth
and industry shares of GDP. Built by `community/build_council_gdp.py`. MTAGDP is
experimental and indicative only, and small districts can move a lot with one
large employer.

Source: Ministry of Business, Innovation and Employment, licensed CC BY 4.0.

## census2023/

2023 Census data from Stats NZ Datafinder, by statistical area 1 (SA1). SA1 is
the smallest geography 2023 Census data is published for (there is no
meshblock-level release).

- `sa1_2023_generalised.gpkg`: SA1 2023 boundaries (generalised, EPSG:2193)
- `dwellings_sa1.parquet`, `households_sa1.parquet`,
  `individuals_sa1_part1.parquet`, `individuals_sa1_part2.parquet`,
  `families_sa1.parquet`: the "2023 Census totals by topic" datasets by SA1,
  with the geometry column removed (join on the SA1 code). Values are kept as
  text exactly as published, including Stats NZ's confidentiality codes.
- `geographic_areas_2023.parquet`: Stats NZ's Geographic Areas Table 2023, one row per
  meshblock with its SA1, SA2, ward, territorial authority, regional council and
  urban/rural codes and names. Used to split SA1-based measures by council.
- `lookups/`: Stats NZ's lookup tables explaining each column code
- `manifest.csv`: title, Datafinder layer ID, SHA-256, rows, columns, date

Fetched by the `Stats NZ 2023 Census (SA1) fetch` workflow, run by hand from
the Actions tab (needs the `STATSNZ_DATAFINDER_KEY` secret). The `only` input
fetches just the named datasets, so the large boundary file isn't re-downloaded.

Source: Stats NZ, licensed under CC BY 4.0.

The SA1-to-EDB concordance built from these and ENA's boundaries is in `network/`.
