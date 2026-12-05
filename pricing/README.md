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
| `access_test` | Result of a test fetch of `pricing_page_url` on 6 Dec 2026 (see below) |
| `fetch_mode` | What the scheduled fetcher should do for this EDB |
| `notes` | Quirks worth knowing |

`access_test`: `links_ok` page loaded and links readable; `links_js` page loaded but document links weren't in the served HTML; `stale` page not updated for the current year; `blocked` fetch refused; `not_tested`.

`fetch_mode`: `scrape` one page; `scrape_multi` two pages or sub-pages; `check_known` watch the page for changes and re-check known URLs; `manual` expect a manual drop into `inbox/`; `inactive` no longer prices separately.

## Current picture (RY27)

- 29 rows, 28 active. Nelson Electricity amalgamated with Network Tasman on 31 March 2026, and the Nelson area is now priced in Network Tasman's schedule.
- Firstlight Network has been Powerco-owned since 31 July 2026, so its RY28 prices may appear on Powerco's site.
- 18 EDBs look straightforward to scrape (`scrape` or `scrape_multi`). Another 5 need the known-URL approach because their links are rendered client-side.
- 5 will probably need a manual drop: Alpine (stale disclosures page), EA Networks, Horizon (blocked), Scanpower, Westpower.
- Schedule URL not yet captured: EA Networks, Electricity Invercargill (behind a sub-page), Horizon, Orion, Scanpower, Westpower.
- Test fetches went through Claude's web tools, not a GitHub runner. The first Action run is the real test, and some sites that loaded here may still refuse it (TLC's PDFs were blocked in October).

## Planned layout

```
pricing/
  sources.csv          this register
  manifest.csv         every document found: code, doc type, pricing year, URL, date found, sha256
  inbox/               manual drops for blocked sites; filed on the next run
  raw/{code}/RY28/     downloaded originals (private repo)
  tariffs_RY27.csv     extracted tariff table (seeded from the Oct 2026 dataset)
  methodology_RY27.csv one-row-per-EDB methodology summary
```
