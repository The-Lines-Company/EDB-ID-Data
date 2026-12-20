# Working in nz-edb-comparison

Instructions for Claude (and anyone else) answering questions or building outputs from this repository. Read
`README.md` first for what the repository holds; this file covers how to use it correctly.

## What this is

A comparison tool for New Zealand electricity distribution businesses (EDBs), built from the Commerce
Commission's Information Disclosure (ID) data and other public sources: DPP4 settings and compliance
statements, pricing schedules, annual reports, Stats NZ price indices, 2023 Census and NZDep2023 community
measures, network boundaries and cost drivers. Maintained by The Lines Company (TLC) and shared with the
industry.

The tool is provided as is and used at the user's own risk (see the disclaimer in `README.md`). When figures are
for formal use (a Board paper, a submission, a public statement), say that they should be checked against the
original source and taken from an approved release.

Users will usually ask comparison questions ("how does our opex per ICP compare with our peers?", "which EDBs
are closest to their SAIDI limit?") or ask for a dashboard. Answer from the files here, compute with code rather
than estimating, and say which file and release the figures came from.

## Where to start

| Need | Use |
|---|---|
| Most metrics, all EDBs, RY2013 on | `edb_metrics_wide.csv` (one row per EDB and year; definitions in `metric_definitions.csv`) |
| Anything else in ID | `EDB_ID_Full_<date>.parquet` with `EDB_ID_Data_Dictionary.json`; see "Querying the raw ID data" |
| DPP4 allowances, quality standards, progress | `dpp/` (see `dpp/README.md`) |
| Assessed SAIDI/SAIFI, quality incentive, revenue wash-up | `dpp/dpp_compliance.csv` (from EDBs' annual compliance statements) |
| Real dollars | `price_indices/` (see "Real and nominal dollars") |
| Prices, discounts, net cost to a customer | `pricing/` (see `pricing/README.md`) |
| Ownership, dividends, trust payments, annual report metrics | `annual_reports/` |
| Community and socioeconomic measures | `community/` (by council), `community/network/` (by EDB, from the SA1-to-EDB concordance) |
| Peer groups | `peer_groups.md` / `peer_groups.csv`, `comcom_groupings.md` / `comcom_groupings.csv`, `peer_screen.py` |
| Network boundaries, zone substation areas, cost drivers (slope, vegetation) | `geospatial/` (ENA boundaries in `geospatial/ena/`) |

Each folder has a README with column definitions, sources and caveats. Read it before using a file for the
first time.

## Conventions

- **EDB names** are exactly as in the ID data (`edb` in `edb_metrics_wide.csv`, `edb_id_name` elsewhere). Use
  them as the join key. Network Tasman and Nelson Electricity operate as one entity from 1 April 2026; the
  combined series is "Network Tasman (incl. Nelson)", with earlier years aggregated from the two disclosures.
- **Years.** RY (regulatory or disclosure year) ends 31 March: RY2026 is the year to 31 March 2026. `yr` in
  the metric library is the observation year, so restated comparatives replace originally disclosed figures.
  Annual reports follow each company's balance date (Aurora, Vector and Marlborough Lines 30 June, Wellington
  Electricity 31 December).
- **Units.** Dollar figures are nominal $000 unless a column name or README says otherwise.
- **Non-exempt EDBs** are listed in `dpp/dpp4_edbs.csv`: 15 on DPP4, with Aurora joining in RY27 after its CPP
  ended on 31 March 2026. Powerco bought Firstlight Network on 31 July 2026, and the Commission is consulting on
  combining their price-quality paths; until that is decided they are kept separate. Only non-exempt EDBs have
  DPP allowances, quality standards and compliance statements.

## Querying the raw ID data

DuckDB is the quickest route. It is not always preinstalled; install it with a timeout, as installs can hang:

```bash
timeout 300 pip install duckdb --break-system-packages
```

Load the parquet into a table (not a view), then filter on `source = 'Year end'` and `network = 'All'` unless a
sub-network is wanted. Records are keyed by `disc_yr` (the year disclosed) and `obs_yr` (the year the figure
relates to; forecasts and comparatives differ from `disc_yr`). `build_metrics.py` shows how the metric library
takes the latest restated value for each year; reuse it rather than writing a new extraction.

## Real and nominal dollars

Pick the deflator by the question being asked, and say which one was used:

- **Comparing with DPP4 allowances** (like for like with how the Commission set them): the DPP4 escalators in
  `price_indices/dpp4_inflators.csv`. Opex is 60% LCI (all sectors, salary and wage rates) and 40% PPI (inputs,
  all industries) plus 0.3% a year. Capex and commissioned assets are All-Groups CGPI plus 0.8% a year. Both use
  March-year averages, with 2024 (year to March 2024) = 1. Deflate allowances with the `*_decision` columns (the
  Commission's own values, from its Input cost inflators model) and actuals with the `*_actual` columns.
  `dpp/dpp4_progress.csv` and `dpp/opex_capex_paths.csv` have this done already.
- **What customers experience** (revenue, prices, bills over time): CPI. Use the March-quarter CPI4 from ID
  Schedule 4(iii) (`dashboard/id_cpi4.csv`) or CPI in `price_indices/statsnz_quarterly.csv`. CPI4 changes base
  in DY2018; chained ratios are unaffected.
- **Actual capital cost inflation in distribution:** the distribution-specific CGPI
  (`cgpi_quarterly_electricity_distribution.csv`, updated by hand each quarter).

## Reliability

- **Assessed vs raw.** The DPP quality standards are measured on assessed values (major events capped at the
  boundary values, notified planned outages weighted). These are in `dpp/dpp_compliance.csv` where an EDB's
  annual compliance statement is held. Raw disclosed Class B and C SAIDI/SAIFI (in the metric library) do not
  cap major events, so a raw figure above a limit is not by itself a breach.
- **Normalised SAIDI/SAIFI are not in ID after RY2024.** For RY2025 on, use the compliance statements.
- Planned SAIDI and SAIFI are limited over the five years of DPP4 (accumulated), so one year's planned figure
  can only be compared with the annual incentive target.

## Peer groups

- `peer_groups.csv` holds structural peer groups by focal EDB. The first, agreed by TLC, is TLC's (Firstlight
  Network, Westpower, The Power Company, Marlborough Lines and Top Energy), with the peer median as the headline.
  `peer_groups.md` explains the rules (density, scale, construction, load density and growth, set before any
  performance metric was looked at). For another EDB, rerun `peer_screen.py` with that EDB as the focus and
  apply the same rules, rather than reusing TLC's group.
- `comcom_groupings.csv` is how the Commission groups EDBs in its Performance Accessibility Tool (size and
  characteristic; regulation type). Offer it as an alternative, never as a replacement for a structural group.

## Known data quirks

- TLC opex: RY2011 is on the 2008 ID basis (not comparable); RY2012 has two figures (2008 ID and 2012
  transitional). RY2013 on is consistent (Schedule 6b(i)). Other EDBs' series have the same break.
- Schedule 8(ii) distribution and transmission split is unreliable for some EDBs and years (for TLC, RY2021 has
  no split and RY2024's components exceed the total). Check before using it in peer comparisons.
- TLC gross line charge revenue (Schedule 3(i)) drops about 20% in nominal terms from RY2020 to RY2021, which is
  unexplained. Confirm against TLC's records before relying on it.
- Some compliance figures were read from images by OCR (Top Energy RY2025) and are flagged in the `note` column.

## Releases and citing figures

- `main` updates automatically: ComCom ID, price indices, geospatial, MTAGDP, Census and pricing workflows merge
  their own pull requests.
- **Approved releases** are the GitHub releases (Releases page). Each has a checks report, a manifest (SHA-256
  of each file) and a data bundle. For anything to be relied on (a Board paper, a submission), use a published
  release and cite its name, for example "nz-edb-comparison v2026.12.21".
- `release/checks.py` runs the release checks. Run it after changing data; a pull request that fails it will
  not be merged.

## Sources, licences and attribution

TLC's own data and documents are CC BY 4.0 and the code is MIT (`LICENSE-DATA.md`, `LICENSE`). Third-party
data keeps its own terms below. Cite the original publisher whenever figures from this repository are used.

| Data | Publisher | Licence and attribution |
|---|---|---|
| Information Disclosure dataset, DPP determinations and models, geospatial data | Commerce Commission | Crown copyright; reuse under the Commission's terms. Cite the dataset release or determination. |
| Annual compliance statements, pricing schedules, annual reports (figures extracted here) | Each EDB or trust | Copyright of each publisher. Extracted figures are cited with their source URL; the documents themselves are not republished here. |
| Price indices (CPI, LCI, PPI, CGPI), 2023 Census, Geographic Areas | Stats NZ | CC BY 4.0: "Source: Stats NZ". |
| Modelled Territorial Authority GDP | MBIE | CC BY 4.0. |
| Domestic electricity price survey (QSDEP) | MBIE | CC BY 4.0. |
| NZDep2023 | University of Otago | Cite: Atkinson J, Salmond C, Crampton P (2024). NZDep2023 Index of Deprivation. Wellington: University of Otago. |
| EDB network boundaries, and network-level measures built from them | Electricity Networks Aotearoa | CC BY-ND 4.0, published here with ENA's agreement (December 2026). Attribute ENA; do not alter the boundaries themselves. |

Not in this repository, and not to be added: the EEA (now EIA) Asset Health Indicator Guide's end-of-life
parameters (copyright; reproduction needs the owner's written permission) and the raw third-party PDFs.

## Working on the repository

- Keep each change to one purpose, on a branch, through a pull request. Data changes go through the checks.
- Write CSVs with Windows line endings (`\r\n`), as the existing files do, and add new files to
  `release/checks_config.py` (`TABLES` for checks, `BUNDLE` for release).
- Record any new source in the source register with its publisher, licence and refresh, and give every
  extracted figure a source URL (and page, where it came from a PDF).
- Several Commission pages list their documents with script, so a plain fetch misses them. Use a direct
  document link instead. Fetchers identify themselves honestly; if a site refuses a fetch, download the
  document by hand rather than disguising the request.
