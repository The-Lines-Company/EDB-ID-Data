# NZ EDB comparison tool: start here

Open data for comparing New Zealand's 29 electricity distribution businesses (EDBs): costs, revenue,
reliability, prices, DPP4 progress, ownership and the communities each network serves. It is built mainly from
the Commerce Commission's Information Disclosure data and kept up to date automatically. The Lines Company (TLC)
maintains it and shares it with the industry. Anyone can use it, with attribution (see "Sources and licences").

## Disclaimer

This tool is provided by The Lines Company (TLC) as is, for information only, and is used at your own risk. TLC
makes no warranty that the data, analysis or any answers generated from it are accurate, complete or current, and
accepts no liability for any loss arising from their use. Figures are compiled from third-party sources, some
extracted from documents by hand or by OCR, and may contain errors. Check anything you rely on against the original
source and use an approved release. The tool is not endorsed by the Commerce Commission, Electricity Networks
Aotearoa or any other publisher of the data, and nothing in it is regulatory, legal or financial advice. Please
report errors as a GitHub issue.

## Three ways to use it

**1. Ask Claude.** Connect Claude to GitHub and point it at this repository
(`The-Lines-Company/nz-edb-comparison`). Claude reads `CLAUDE.md`, which sets out the conventions, deflators and
caveats, so you get the same answers TLC does. Ask questions in plain language, or ask for a dashboard. For
example:

- "Compare opex per ICP for the Medium rural EDBs over the last five years, in real terms."
- "Which non-exempt EDBs are closest to their DPP4 unplanned SAIDI limit, on assessed figures?"
- "How does our RY26 opex compare with our DPP4 allowance in 2024 dollars?"
- "What does an 8,000 kWh household pay in lines charges on each network, after discounts and trust payments?"
- "Build a peer group for [EDB] using the same structural rules as TLC's."
- "Make a dashboard of distribution revenue per ICP for my peer group."

**2. Download an approved release.** The Releases page has each approved version as a zip of the
dashboard-ready files, with a checks report and a manifest. Use a release (and quote its name) for anything you
will rely on, such as a Board paper or a submission.

**3. Use the files directly.** Everything is CSV or Parquet. `edb_metrics_wide.csv` (one row per EDB and year)
answers most questions; the full ID dataset is `EDB_ID_Full_<date>.parquet`. See `CLAUDE.md` for how to query it.

## What's in it

| Folder or file | Contents |
|---|---|
| `edb_metrics_wide.csv`, `metric_definitions.csv` | Curated metric library from ID, all EDBs, RY2013 on: scale, network, opex and capex by category, revenue, RAB, reliability, interruptions |
| `EDB_ID_Full_<date>.parquet`, `EDB_ID_Data_Dictionary.json`, `EDB_ID_Version_History.json` | The Commission's full consolidated ID dataset, as published |
| `dpp/` | DPP4 determination figures (revenue, opex and capex allowances, quality standards), EDBs' annual compliance statement figures (assessed SAIDI/SAIFI, quality incentive, wash-up) and progress against them, nominal and in constant 2024 dollars |
| `price_indices/` | Stats NZ CPI, LCI, PPI and CGPI, and the DPP4 opex and capex escalators (rebuilt and the Commission's own) |
| `pricing/` | Where each EDB publishes its pricing documents; RY27 residential tariffs; annual charge and net cost for a standard household; time-of-use band alignment; MBIE's domestic price survey cross-check |
| `annual_reports/` | Ownership of each network, its annual reports and its owning trust's, and extracted figures (discounts, rebates, dividends and other metrics not in ID) |
| `community/` | 2023 Census and NZDep2023 measures and MBIE district GDP, by council and by network |
| `geospatial/` | The Commission's zone substation areas, ENA network boundaries, and cost drivers (terrain slope, vegetation) |
| `peer_groups.*`, `peer_screen.py`, `comcom_groupings.*` | TLC's structural peer group and the method to build one for any EDB; the Commission's own EDB groupings |
| `release/` | Release checks and the release process |

Each folder has a README with column definitions, sources and caveats.

## How it stays current

Scheduled workflows check for new Commission ID releases, price indices, geospatial data, Census and MBIE data,
and EDB pricing documents, and merge them into `main` after the checks pass. `main` is always the latest data.
Approved releases are cut from it after review: the checks run, a draft release is created, and publishing the
draft is the approval.

## Sources and licences

TLC's own data and documents are licensed CC BY 4.0 and the code MIT (see `LICENSE-DATA.md` and `LICENSE`).
Third-party data keeps its own terms: please cite the original publisher when you use figures from here, and
the release you took them from.

- **Commerce Commission:** Information Disclosure dataset, DPP determinations and models, geospatial data.
- **Stats NZ:** price indices, 2023 Census (CC BY 4.0).
- **MBIE:** Modelled Territorial Authority GDP, domestic electricity price survey (CC BY 4.0).
- **University of Otago:** NZDep2023 (Atkinson J, Salmond C, Crampton P, 2024).
- **Electricity Networks Aotearoa:** EDB network boundaries (CC BY-ND 4.0), published here with ENA's agreement.
- **EDBs and their trusts:** pricing schedules, annual reports and compliance statements. Figures extracted from
  them carry their source URL; the documents themselves are not republished.

`CLAUDE.md` has the full attribution table.

## Questions, corrections and contributions

Open an issue for a question or a figure that looks wrong, with the file, EDB and year. Corrections and
additions are welcome as pull requests; they go through the same checks as the automated updates.
