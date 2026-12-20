# Geospatial data

## ena/

EDB network boundaries from Electricity Networks Aotearoa (NationalMap layer
92225, "NetworkBoundaries"), as GeoJSON in EPSG:2193:
`ena_network_boundaries.geojson`, with `manifest.csv` recording the source,
SHA-256 and retrieval date. Fetched by the `Fetch ENA network boundaries`
workflow, run by hand; it needs a NationalMap API key in the
`NATIONALMAP_API_KEY` repository secret.

Licence: CC BY-ND 4.0, published here with ENA's agreement (December 2026).
Attribute ENA, and do not publish altered versions of the boundaries. Measures
built from them (SA1 assignment, community measures by EDB) are in
`../community/network/`.

## comcom/

Zone substation supply areas (polygons, with feeders and voltages) and
substation points, as disclosed by EDBs under
Information Disclosure (introduced by the 2024 targeted ID review) and
published by the Commerce Commission as one GeoPackage per disclosure year on
the [Information disclosed by electricity distributors](https://www.comcom.govt.nz/regulated-industries/electricity-lines/electricity-distributor-performance-and-data/information-disclosed-by-electricity-distributors/)
page (Geospatial heading). ComCom's online
[zone substation map](https://www.comcom.govt.nz/regulated-industries/electricity-lines/electricity-distributor-performance-and-data/zone-substation-map-for-electricity-distributors/)
shows the same data, simplified to 100 m. The file has no separate network
boundary layer, and supply areas cover only part of some EDBs' territory, so
network outlines come from ENA's boundary layer (`ena/`).

- `EDB_ID_zone_substations_<YYYY-MM-DD>.gpkg`: the file as downloaded, renamed
  to a zero-padded date. Earlier years are kept because boundaries can change.
- `manifest.csv`: date, file name, source URL, SHA-256, size and retrieval date
  for each file held.

Updated by the `ComCom geospatial data update` workflow
(`.github/workflows/comcom-geospatial-update.yml`), which checks monthly and
can be run by hand from the Actions tab.

Source: Commerce Commission, EDB Information Disclosure. Check ComCom's terms
of use before republishing derived data.
