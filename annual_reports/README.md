# Annual reports register

A register of who owns each electricity distributor and where its annual reports are, plus the
reports of the trusts that own them. It's the starting point for the discount, rebate, dividend and
financial metrics that aren't in information disclosure. ID has no dividends, and only EA Networks
and Westpower report material discretionary discounts in Schedule 5a.

Coverage is FY24 to FY26. FY means the year ending 31 March, except Aurora Energy, Vector and
Marlborough Lines, which end on 30 June.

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
| `status` | `found` or `to_find` |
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
