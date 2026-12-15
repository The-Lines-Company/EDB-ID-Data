# DPP4 (2025-2030 default price-quality path)

Figures from the Commerce Commission's *Electricity Distribution Services Default Price-Quality Path
Determination 2025*, consolidated as at 23 November 2026 (includes the Aurora transition, the Network
Tasman and Nelson merger, the quality incentive correction and the Wellington Electricity and Horizon
reopeners). The raw documents are kept in the private EDB-Regulatory-raw repo; `extract_dpp4.py` reads the
determination text and checks every table has the expected values for all 15 non-exempt EDBs.

| File | What it holds | Determination |
|---|---|---|
| `dpp4_edbs.csv` | The 15 non-exempt EDBs, their names in the ID data, first DPP4 year | Sch 1.1 |
| `dpp4_revenue.csv` | Forecast net allowable revenue for the first year (starting price), X factor, reopener increments | Sch 1.1, 1.1A, 1.2 |
| `dpp4_allowances.csv` | Forecast opex and forecast value of commissioned assets by year (nominal $000), forecast CPI | Sch 2.2 |
| `dpp4_quality.csv` | Unplanned SAIDI/SAIFI limits and boundary values, incentive targets, caps and rates, planned 5-year limits | Sch 3.1-3.3, 4 |
| `dpp4_progress.csv` | Disclosed results (opex, assets commissioned, raw SAIDI/SAIFI) against the above, by EDB and year | built by `build_dpp4_progress.py` |

Notes:
- All EDBs not listed are exempt (consumer-owned) and not subject to price-quality regulation.
- Aurora was on a CPP until 31 March 2026; its DPP4 figures start in RY27.
- Electricity Ashburton Limited is EA Networks; Network Tasman includes Nelson Electricity.
- Opex and commissioned assets are compared with nominal forecasts; the IRIS restates these for actual CPI.
- Reliability uses raw disclosed SAIDI/SAIFI. The values assessed against the standards cap major events at the
  boundary values (and treat notified planned outages differently); they are in each EDB's annual compliance
  statement, not in information disclosure, so a raw figure above the limit does not by itself mean a breach.
- Draft decisions not yet in the determination (Firstlight quality standards variation, OtagoNet catastrophic
  event reopener) are not reflected.

## Compliance statements

`compliance_documents.csv` lists each non-exempt EDB's annual compliance statement (after the year: assessed
SAIDI/SAIFI against the standards, quality incentive, revenue wash-up) and annual price-setting compliance
statement (before the year: forecast revenue from prices against forecast allowable revenue), RY25-RY27.
`status` is found (URL known), manual (download by hand) or to_find. The PDFs are fetched into the private
EDB-Regulatory-raw repo; extracted figures are in `dpp_compliance.csv`: planned and unplanned SAIDI/SAIFI assessed values, quality incentive adjustment, actual allowable revenue, actual revenue and wash-up accrual, each with the page it was read from (`compliance_build.py` in EDB-Regulatory-raw checks every figure appears on that page). Each row also carries the unplanned SAIDI/SAIFI limits that applied that year (DPP3 for RY25, DPP4 for RY26, Aurora's CPP for both), so an EDB's position against its own limit can be compared across the change of period. Held so far: RY26 for TLC, Top Energy, Orion, Powerco, Network Tasman, OtagoNet, Firstlight, Wellington Electricity and Aurora; RY25 for TLC, Electricity Invercargill, Network Tasman (before the Nelson merger), Orion, OtagoNet, Powerco, Wellington Electricity, Firstlight and Aurora. Normalised reliability is no longer in information disclosure after RY24, so these statements are the only public source.
