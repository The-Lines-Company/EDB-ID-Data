# TLC peer group: definition and rationale

Agreed 11 December 2026. Membership is in `peer_groups.csv`; the screen is reproduced by `peer_screen.py`.

## Purpose

The default peer group is the set of EDBs that The Lines Company (TLC) is compared against in the comparison tool unless another grouping is chosen. It answers one question: how does TLC perform against networks facing similar structural conditions? It is not a list of best performers or an aspirational benchmark; those belong in a separate "practice frontier" view.

The definition was agreed before peer results were reviewed on any performance metric, so membership is not influenced by how TLC compares.

## Principles

1. **Structural, not performance-based.** Membership depends only on characteristics largely outside management's control in the short term: density, scale, network construction, load density and growth.
2. **Transparent rules.** Each test is a stated threshold that can be checked against public ID data. Statistical methods are used only as a cross-check.
3. **Stable membership.** Membership is set on a three-year base period and reviewed every three years, or earlier if an EDB in or near the group changes structurally (for example an amalgamation). It does not move with each year's data.
4. **Five to eight peers.** Enough that one unusual EDB does not dominate, few enough to remain a genuine peer group.

## Data

- **Source:** Commerce Commission EDB Information Disclosure, consolidated dataset release of 1 September 2026; year-end disclosures; network = All; latest restated values (via `build_metrics.py`).
- **Base period:** average of RY2024 to RY2026. Growth is measured over RY2019 to RY2026.
- **Network Tasman** is treated as the combined "Network Tasman (incl. Nelson)" series; pre-RY2026 figures are aggregated from the two separate disclosures.

## Variables

| Variable | Definition | Source | Why it matters |
|---|---|---|---|
| Connection density | Average ICPs ÷ total circuit length for supply | 8(i), 9c | Main driver of cost per customer and of a network's urban/rural character |
| Scale | √(average ICPs × circuit km) | 8(i), 9c | Spread of fixed and corporate cost; separate from density by design |
| Overhead share | Overhead km ÷ total circuit km | 9c | Exposure to weather, vegetation and fault rates; asset mix |
| Demand density | Maximum coincident system demand (kW) ÷ circuit km | 9e(ii), 9c | Separates networks carrying heavy irrigation or industrial load at similar connection density |
| ICP growth | Compound annual growth in average ICPs, RY2019 to RY2026 | 8(i) | Networks building for growth have different capex profiles and cost drivers from those renewing in place |

Density and scale are used together because they measure different things: the geometric mean captures size, density captures character, and between them they carry the same information as ICPs and line length.

## Screening rules

An EDB is in TLC's default peer group if all of the following hold:

1. Connection density of **9 ICP/km or less**
2. Overhead share of **75% or more**
3. Scale between **half and double TLC's** (5,211 to 20,846 on the base period)
4. Demand density of **30 kW/km or less**
5. ICP growth of **2% a year or less**

## Result

| EDB | ICP/km | Scale | Overhead | kW/km | ICP growth |
|---|---|---|---|---|---|
| *The Lines Company* | *5.4* | *10,420* | *91%* | *16* | *0.4%* |
| Firstlight Network | 6.6 | 10,170 | 89% | 17 | 0.3% |
| Westpower | 6.6 | 5,630 | 87% | 19 | 1.0% |
| The Power Company | 4.2 | 18,430 | 95% | 21 | 0.9% |
| Marlborough Lines | 7.7 | 9,800 | 80% | 21 | 0.9% |
| Top Energy | 8.1 | 12,060 | 76% | 17 | 1.1% |

**Headline statistic: peer median**, not mean, so that no single peer drives the comparison.

### EDBs close to the group but excluded

| EDB | Fails | Detail |
|---|---|---|
| OtagoNet | Growth | 3.9% a year; structurally the second-closest network to TLC on the other four variables |
| MainPower NZ | Growth | 2.3% a year; also borderline on density (8.7) and scale |
| Alpine Energy | Demand density | 35 kW/km (irrigation load) |
| Network Waitaki | Demand density | 35 kW/km (irrigation load); scale also just below the band |
| Centralines | Scale | 4,170, under half TLC's |

## Cross-checks

`peer_screen.py` runs two independent methods on density, scale, overhead share and demand density (density, scale and demand logged; all standardised). Growth is deliberately left out of the cross-checks, so they test whether the members are structurally similar to TLC.

- **Nearest neighbours.** All five members are among the six EDBs closest to TLC. The other one is OtagoNet, excluded on growth.
- **k-means clustering** with 4, 5 and 6 clusters over 20 seeds. Firstlight Network and The Power Company group with TLC in every run; Westpower in every run with 4 and 5 clusters; Marlborough Lines and Top Energy in a majority of runs with 4 clusters and less often with more.

The methods agree on the core, and Marlborough Lines and Top Energy are the members closest to the edge.

## Known limitations

- **Terrain is not captured.** The Schedule 9c remote/rugged classification is self-assessed and not applied consistently (Top Energy reports 0.1% of overhead circuit as remote or rugged, Scanpower none, TLC 16%, OtagoNet 69%), so it is not used. Differences in terrain and climate within the group should be considered when reading the results, particularly for reliability and vegetation costs.
- **Regulatory status.** Exempt and non-exempt EDBs face different quality incentives. Exempt status is not in the ID dataset; it is taken from `dpp/dpp4_edbs.csv` and the Commission's Regulation type grouping in `comcom_groupings.csv`, which agree.
- **Shared management.** The Power Company is managed by PowerNet. With OtagoNet excluded on growth, the group no longer contains two PowerNet-managed networks.

## Other groupings

- **Small rural overlay** (`small_rural` in `peer_groups.csv`): the default group plus Centralines, Scanpower and Buller Electricity, for scale-sensitive measures such as non-network opex.
- **Reliability overlay:** the default group restricted to non-exempt EDBs (status from `comcom_groupings.csv`).
- **Commerce Commission groupings** (`comcom_groupings.csv`, see `comcom_groupings.md`): the Commission's own Size & Characteristic and Regulation type groupings from its Performance Accessibility Tool, to show how the regulator is likely to see TLC's peers.
- **Ownership overlay:** trust, council and private/listed; to be defined with the annual report layer.
- **Custom selection:** available in every dashboard; it does not change the default.

## Review

Membership is reviewed every three years, when a new base period is available (next review on RY2027 to RY2029 data), or earlier if an EDB in or near the group changes structurally. `peer_screen.py` warns if the rules give a different group from `peer_groups.csv`; membership changes only at review, and any change is recorded here with the reason.

### Change log

- 11 December 2026: group agreed (five peers). MainPower NZ and OtagoNet excluded on ICP growth.
