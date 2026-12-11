# Community and socioeconomic data

Socioeconomic data for comparing the communities EDBs serve (deprivation,
income, tenure, heating, dwelling condition, population).

## council_community_measures.csv

Community and socioeconomic measures for each district council (67 councils
plus a New Zealand row): population, age, tenure, rent, heating, damp and mould,
household income, occupancy and dwelling growth. Every household in a council is
included, whichever network serves it, so no network boundaries are involved.
Built by `community/build_council_measures.py` from the files in `census2023/`.
NZDep2023 columns are left out here because the University of Otago states no
licence for republishing; they are in the private repo's version.

Source: Stats NZ 2023 Census, licensed CC BY 4.0.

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

The SA1-to-EDB concordance is built from ENA network boundaries and is kept in
the private EDB-Licensed-Data repo until ENA agrees to publication.
