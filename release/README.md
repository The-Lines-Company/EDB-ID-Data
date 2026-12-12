# Approved data releases

Working data on `main` updates automatically (ComCom ID, price indices,
geospatial, MTAGDP and pricing workflows merge their own pull requests). Pages
that people are told they can rely on use **approved releases** instead.

## How a release works

1. **Checks run all the time.** The `Data checks` workflow runs
   `release/checks.py` on every change to `main`, on pull requests and weekly.
   Errors (missing files or columns, duplicate keys, values out of range,
   EDBs missing, manifests that don't match their files) fail the run.
   Warnings (large year-on-year moves, totals that don't add up, stale price
   indices) are reported for review.
2. **Prepare a release.** Run `Prepare data release` from the Actions tab. It
   stops if any check fails. Otherwise it bundles the dashboard-ready files
   listed in `BUNDLE` in `checks_config.py`, compares them with the last
   approved release and creates a **draft** GitHub release with the notes, the
   checks report, a manifest (SHA-256 of each file) and a zip of the data.
3. **Approve.** The approver reviews the draft (changes, warnings) and
   publishes it. Publishing is the approval. Nothing reaches approved pages
   until then. A draft can be deleted if it shouldn't go ahead.
4. **Update approved pages** from the published release's data bundle, and
   show the release name on the page.

Approver: the Chief Executive (Mike Fox) until a delegate is named.

## Changing the checks

Edit `release/checks_config.py`: add a `TABLES` entry for a new file, a
`MANIFESTS` entry for a fetched-source manifest, or a function in `CUSTOM`.
Add new dashboard-ready outputs to `BUNDLE`.
