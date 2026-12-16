# Commerce Commission groupings

`comcom_groupings.csv` records how the Commerce Commission groups EDBs in its Performance Accessibility Tool (PAT). Dashboards offer it as the "Commerce Commission groupings" option, to show how the regulator is likely to see an EDB's peers. It sits alongside TLC's own structural peer group (`peer_groups.md`) and does not replace it.

## Source

- **Where:** Commerce Commission Performance Accessibility Tool for electricity distributors (Tableau Public), "Choose EDB grouping" filter, read from the chart tooltips.
- **Data year:** 2026. **Taken:** 17 December 2026.
- **Update:** by hand. The groupings exist only inside the Tableau tool, with no file to fetch. Recheck when the Commission refreshes the PAT for a new data year, and add rows for the new `data_year` without overwriting the old ones.
- **Licence:** published by the Commission on its public tool.

## Schemes

**Size & Characteristic** (seven groups). The PAT guidance notes say this grouping is based on customer numbers, the largest urban base, and whether the network is predominantly underground. The Commission does not publish thresholds.

| Order | Group | EDBs |
|---|---|---|
| 1 | Large EDB with major city | Orion NZ, Vector Lines, WEL Networks, Wellington Electricity |
| 2 | Large EDB with secondary city | Aurora Energy, Powerco, Unison Networks |
| 3 | Intermediate regional EDB | EA Networks, Firstlight Network, Horizon Networks, Marlborough Lines, Network Waitaki, Northpower, Waipa Networks |
| 4 | Medium regional EDB | Alpine Energy, Counties Energy, Electra, MainPower NZ, Network Tasman |
| 5 | Medium rural EDB | OtagoNet, The Lines Company, The Power Company, Top Energy, Westpower |
| 6 | Small rural EDB | Buller Electricity, Centralines, Scanpower |
| 7 | Small underground EDB | Electricity Invercargill, Nelson Electricity |

**Regulation type** (two groups): price-quality regulated (16) and exempt (13). This matches `dpp/dpp4_edbs.csv`, and a release check warns if the two ever disagree.

## Columns

| Column | Meaning |
|---|---|
| `edb_id_name` | EDB name as used in `edb_metrics_wide.csv` |
| `scheme` | `Size & Characteristic` or `Regulation type` |
| `group` | Group name as shown in the PAT |
| `group_order` | Display order, largest to smallest (Size & Characteristic) or regulated first |
| `source`, `data_year`, `as_at` | Where and when the assignment was read |
| `assigned_by` | `comcom` if read from the PAT; `tlc_assigned` if TLC filled a gap |
| `note` | Reason for any `tlc_assigned` row |

## TLC-assigned rows

The PAT still lists Network Tasman and Nelson Electricity separately, in different Size & Characteristic groups. This repo also carries the combined series "Network Tasman (incl. Nelson)", so it needs a group. It follows Network Tasman (Medium regional EDB), the larger network. Its regulation type is price-quality regulated, as both merged EDBs are. Both rows are marked `tlc_assigned` so they are not presented as the Commission's view.

## Reading it alongside TLC's peer group

The Commission's Medium rural group shares three members with TLC's default peer group (The Power Company, Top Energy, Westpower). It adds OtagoNet, which TLC's screen excludes on ICP growth. It leaves out Firstlight Network and Marlborough Lines, which the Commission places in the Intermediate regional group. Where the two views give different answers, both should be shown.
