# EDB pricing document register

`sources.csv` lists where each NZ EDB publishes its pricing schedule and pricing methodology. It has one row per EDB, named exactly as in the ID dataset (`edb` in `edb_metrics_wide.csv`), so it joins straight onto the ID data. Built 6 December 2026 against the RY27 (1 April 2026) documents.

## Columns

| Column | Meaning |
|---|---|
| `edb_id_name` | EDB name as used in the ID dataset (join key) |
| `code` | Short code, used for folder names under `raw/` |
| `display_name` | Name for display (macrons included) |
| `status` | Active, merged or ownership change |
| `pricing_page_url` | Page the fetcher checks for new documents |
| `alt_page_url` | Second page where documents are split across pages |
| `schedule_ry27_url` | Current pricing schedule (baseline for change detection) |
| `methodology_ry27_url` | Current pricing methodology |
| `other_ry27_urls` | Other current pricing documents (extra regional schedules, pricing policy, cost of supply model), separated by `;` |
| `doc_patterns` | Filename or path fragments that identify pricing documents on the page, separated by `;` |
| `allowed_hosts` | Extra websites the fetcher may download this EDB's documents from, beyond those in its URLs (e.g. a file-hosting service the links redirect to), separated by `;`. The fetcher refuses any other host |
| `access_test` | Result of a test fetch of `pricing_page_url` on 6 Dec 2026 (see below) |
| `runner_result` | What happened for this EDB on the first GitHub Actions run |
| `fetch_mode` | What the scheduled fetcher should do for this EDB |
| `notes` | Quirks worth knowing |

`access_test`: `links_ok` page loaded and links readable; `links_js` page loaded but document links weren't in the served HTML; `stale` page not updated for the current year; `blocked` fetch refused; `not_tested`.

`fetch_mode`: `scrape` one page; `scrape_multi` two pages or sub-pages; `check_known` watch the page for changes and re-check known URLs; `manual` expect a manual drop into `inbox/`; `inactive` no longer prices separately.

## Files

| File | Contents |
|---|---|
| `sources.csv` | The register (one row per EDB) |
| `manifest.csv` | Every pricing document the fetcher holds: EDB, type, pricing year, file name, source URL, SHA-256, date found. Copied from the private `EDB-pricing-raw` repo, which holds the files themselves |
| `tariffs_RY27_residential.csv` | Standard (non-LFC) residential tariff for each pricing region, 1 April 2026: fixed charge, band rates, posted discounts, source and caveats. 43 tariffs across 28 EDBs |
| `tariffs_RY27_residential_bands.csv` | When each band applies: one row per rule (months, weekdays/weekends, hours). Rules are in priority order per tariff, first match wins, and the last row is "all other times" |

| `tou_alignment.py` | Builds the two ToU alignment files below from the tariff tables (`python pricing/tou_alignment.py`) |
| `tou_band_summary_RY27.csv` | One row per tariff: structure, winter weekday peak window, shoulder, weekend treatment, summer peak, overlap with the common peak core (07:00-09:30 and 17:30-20:00), pattern group, and whether the bands were checked against the documents |
| `tou_halfhour_matrix_RY27.csv` | Band class (peak, shoulder, low, day, flat) for every tariff x season (July / January) x weekday/weekend x half-hour |
| `loadshape_residential.csv` | Stylised residential load shape: share of annual kWh in each month x weekday/weekend x half-hour (1,152 buckets summing to 1). Winter-peaking, written as an assumption in October 2026, not measured data; replace with interval data to sharpen results |
| `annual_charge.py` | Prices any annual consumption on every tariff using the two tables and the load shape (`python pricing/annual_charge.py --kwh 8000`) |
| `annual_charge_8000kWh_RY27.csv` | Output for 8,000 kWh: fixed, variable, gross, c/kWh, fixed share, posted discount, net, rank |

`bands_check` in the tariff table records the 6 Dec 2026 check of band hours against the downloaded schedules and methodologies: 31 tariffs confirmed, 6 corrected (Powerco and Wellington winter is April to September, not May to September; Powerco North Coromandel peak includes weekends), Horizon and Waipā days not stated, Westpower hours not stated.

All prices are $ excluding GST. `pricing_year` is the year prices start (RY2027 is 2026).

The RY27 tariff tables were compiled in October 2026 from the published schedules (and copies supplied for TLC, Horizon, Scanpower, Westpower and EA Networks). Assumptions are flagged in `notes`, mostly where a schedule doesn't state band hours or winter months. Vector's transmission is an estimate because Vector bills it to retailers by GXP.

## Annual charge method

Annual kWh is spread over the load-shape buckets, and each bucket is priced at the band whose rule matches its month, day type and start time (first match wins, else the default band). kWh are grossed up by the tariff's loss factor where a schedule prices at the GXP (OtagoNet, Scanpower), and Vector's estimated transmission adder is included. Fixed charge x 365. Gross excludes discounts; posted discounts are shown separately and netted off in `total_net` (discounts paid outside schedules, e.g. trust dividends, aren't included). Public holidays are treated as normal days. These are standard (non-LFC) tariffs: at 8,000 kWh Electra technically puts a customer on its low-user tariff.

## Status (6 Dec 2026)

- **All 28 active EDBs** have their RY27 pricing schedule (or pricing policy with the rates) and pricing methodology on file: 89 documents.
- 22 EDBs are collected automatically. Alpine, Buller, Horizon and Unison block GitHub's servers, and Scanpower and Westpower (schedule) don't link their documents online, so these six came in as manual drops. A Claude scheduled task watches the four blocked sites and notifies when new documents appear.
- Electra's and OtagoNet's methodology files had moved since the register was built; the scraper found the new locations, and the register now holds them.

`runner_result` in the register records what happened for each EDB on that run.

## Planned layout

```
pricing/                     (this repo, public)
  sources.csv  manifest.csv  tariffs_RY27_residential*.csv
EDB-pricing-raw              (private)
  raw/{CODE}/{year}/         downloaded originals
  inbox/                     manual drops for blocked sites
  manifest.csv               master manifest
```
