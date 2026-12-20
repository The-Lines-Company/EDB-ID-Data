# Data governance for the EDB comparison tool

- `source_register.csv` lists every dataset across nz-edb-comparison (public) and the
  private companion repos (raw documents, and EDB-Licensed-Data for the EEA guide values): who publishes it, its licence,
  whether it can be published, how and how often it refreshes, what it's used
  for and who owns it. The release checks warn if a known data folder is
  missing from it. Add a row whenever a new source comes in.
- Approved releases: see `release/README.md`.
