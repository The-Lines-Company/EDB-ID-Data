# Annual reports register

A register of who owns each electricity distributor and where its annual reports are, plus the
reports of the trusts that own them. It's the starting point for the discount, rebate, dividend and
financial metrics that aren't in information disclosure. ID has no dividends, and only EA Networks
and Westpower report material discretionary discounts in Schedule 5a.

Coverage is FY24 to FY26. FY means the year ending 31 March, except Aurora Energy, Vector and
Marlborough Lines, which end on 30 June, and Wellington Electricity, which ends on 31 December.

## Files

**`ownership.csv`**: one row per owner of each network (`edb_id_name` matches the ID data).

| Column | Meaning |
|---|---|
| `owner_type` | `consumer_trust` (beneficiaries are connected consumers), `community_trust` (grants and community purposes), `council`, `consumer_cooperative`, `listed` (public float), `investor`, `network` (owned by another EDB) |
| `share_pct` | Shareholding. Current shares for each network add to 100. |
| `period_from`, `period_to` | Only set where ownership changed in or around FY24–26 |
| `beneficiaries` | Who the owner holds the shares for |
| `value_channel` | How value reaches consumers or owners: `network_discount`, `network_rebate`, `trust_dividend_to_consumers`, `trust_rebate_to_consumers`, `grants`, `council_dividend`, `shareholder_dividend`, or `tbc` |
| `source_url` | Where the ownership was confirmed |

**`documents.csv`**: one row per entity and FY: networks (`entity_role` = `network`) and owning
trusts (`owner_trust`).

| Column | Meaning |
|---|---|
| `doc_type` | `annual_report`, `financial_statements`, `group_annual_report`, `integrated_report`, `trust_annual_report`, `trust_annual_review`, `trust_financial_statements` |
| `url` | Direct link to the document, where found |
| `status` | `found` (link works for the fetch), `manual` (downloaded by hand, no direct link) or `to_find` |
| `listing_page` | The page where the entity lists its reports, where known |

## How it's used

1. Raw PDFs are fetched into the private **EDB-pricing-raw** repo (`annual_reports/`). Each report
   is copyright of its publisher, so the PDFs aren't published here.
2. Figures are read from each report and recorded with the page they came from, so every number can
   be checked.
3. Extracted figures are facts from published reports, so they're kept in this repo.

## Things to keep in mind

- **Beneficiaries aren't always the whole network.** For example, Entrust pays consumers in central,
  east and south Auckland only, HBPCT pays Napier and Hastings consumers but not those in Unison's
  Taupō and Rotorua areas, and MainPower's former Kaiapoi network customers don't qualify. Per-ICP
  figures need the right denominator.
- **Don't double count.** A dividend paid to a trust funds the trust's distribution, so community
  return is network discounts and rebates plus trust distributions to consumers, not dividends as
  well.
- **Ownership changes:** Firstlight (Clarus/Igneo to 30 July 2026, Powerco from 31 July 2026) and
  OtagoNet (100% The Power Company from November 2024).

## Figures from the reports

**`metrics_long.csv`**: one row per figure read from a report, in $000 (employees as a count).

| Column | Meaning |
|---|---|
| `metric` | `revenue_total`, `line_revenue_gross`, `discount`, `npat`, `npat_continuing`, `total_assets`, `total_liabilities`, `total_equity`, `borrowings`, `cash`, `interest_paid`, `opcf`, `dividends_paid`, `employees` |
| `basis` | `group` (consolidated accounts, which may include contracting, generation, fibre or other businesses) or `company` (the network company alone, where the report gives it) |
| `source_file`, `source_url`, `page`, `label_in_report` | Where the figure is: the stored PDF (private repo), its public link, the page and the line label |
| `note` | How to read it. Figures with no page are sums of two lines (for example current plus non-current borrowings); the note names the lines and page |

How the figures were read:

- The latest report supplies the current year and the prior year. Restated comparatives are used where a later report re-presents an earlier year (Electra and EIL after asset sales, Orion and Vector reclassifications).
- Every figure is checked to sit on a line with the matching label in its report. 186 comparatives were also matched against the same year's own report.
- `discount` is the network's discount or rebate to consumers excluding GST, as reported. Some networks show it as an amount paid in the year and others as an amount accrued for payment the next year; the note says which.
- `borrowings` is interest-bearing debt excluding lease liabilities.
- `dividends_paid` is cash paid to shareholders in the year.

The extraction code and the record of each figure are in the private EDB-Annual-Reports-raw repo
(`extraction/`), next to the PDFs.

**`ar_metrics_wide.csv`**: built by `build_ar_metrics.py`, one row per network, year and basis.

| Measure | Definition |
|---|---|
| `discount_per_icp` | Discount ($) divided by ID average ICPs |
| `discount_pct_of_lines_rev` | Discount as a share of ID line charge revenue plus the discount (lines revenue before discount) |
| `dividends_per_icp` | Dividends paid ($) per ID ICP. For group accounts this includes dividends funded by non-network businesses |
| `net_debt` | Borrowings less cash |
| `gearing_pct` | Net debt / (net debt + equity). Book equity, so revalued networks show lower gearing than on a regulatory (RAB) basis |
| `debt_to_equity` | Borrowings / equity |
| `cash_interest_cover` | (Operating cash flow + interest paid) / interest paid |
| `ocf_to_net_debt_pct` | Operating cash flow / net debt; a proxy for FFO to debt, as operating cash flow includes working capital movements |
| `npat_to_equity_pct`, `equity_to_assets_pct` | Book returns and equity share |
| `community_return_per_icp` | Network discounts and rebates per ICP for now. Trust distributions to consumers are added once the trust reports are read |

**Notes on particular networks:**

- Powerco: borrowings exclude related party (shareholder) loans, about $350m to $390m, which are shown in the note. Its equity share of assets is about 10% to 13% partly for that reason. The FY24 to FY26 statements are scanned images and were read by OCR.
- Wellington Electricity's year ends 31 December, so FY25 is calendar 2025.
- Aurora, Vector and Marlborough Lines years end 30 June.
- Unison and Alpine give no network discount in their own accounts; the owner trusts (HBPCT and LineTrust South Canterbury) make the payment to consumers.
- The Power Company's FY25 report prints term loans of 355,482, which does not add to its own non-current total; the FY26 comparative of 335,482 is used.

**Gaps:**

- Firstlight, Horizon and Nelson Electricity: no company figures yet.
- OtagoNet sits inside The Power Company group from November 2024.
- Wellington Electricity FY26 (calendar 2026) is due around April 2027.
- Trust reports (distributions to consumers) are not yet read.
