# Geospatial data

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
network outlines come from ENA's boundary layer (held privately in
EDB-Licensed-Data).

- `EDB_ID_zone_substations_<YYYY-MM-DD>.gpkg`: the file as downloaded, renamed
  to a zero-padded date. Earlier years are kept because boundaries can change.
- `manifest.csv`: date, file name, source URL, SHA-256, size and retrieval date
  for each file held.

Updated by the `ComCom geospatial data update` workflow
(`.github/workflows/comcom-geospatial-update.yml`), which checks monthly and
can be run by hand from the Actions tab.

Source: Commerce Commission, EDB Information Disclosure. Check ComCom's terms
of use before republishing derived data.
