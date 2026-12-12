"""Release checks for EDB-ID-Data (public). Used by release/checks.py.

Each TABLES entry checks one file (the last match if the name has a wildcard).
Keys: columns (must exist), rows (min, max), unique (key columns), ranges
({column or prefix*: (min, max)}), not_null, coverage (distinct values, optionally
in the latest period), yoy_jump (warn on year-on-year moves), total_row (parts
should add up to a total row), fresh (warn when the latest period is old).
"""

REPO = "EDB-ID-Data"

PCT = (0, 100)

TABLES = [
    {
        "file": "EDB_ID_Full_*.parquet",
        "columns": ["edb", "disc_yr", "schedule"],
        "rows": (100000, None),
        "coverage": {"column": "edb", "at_least": 28, "latest_of": "disc_yr"},
    },
    {
        "file": "edb_metrics_wide.csv",
        "columns": ["edb", "yr", "icps_avg", "opex", "line_rev", "circuit_km", "saidi_b", "saifi_b"],
        "unique": ["edb", "yr"],
        "coverage": {"column": "edb", "at_least": 28, "latest_of": "yr"},
        "ranges": {"icps_avg": (0, 1_000_000), "circuit_km": (0, 50_000), "ug_share": (0, 1)},
        "yoy_jump": {"by": "edb", "time": "yr", "columns": ["icps_avg", "opex", "line_rev", "capex_total", "circuit_km"],
                     "limit_pct": 30},
    },
    {
        "file": "metric_definitions.csv",
        "columns": ["metric", "label", "group", "units", "type", "definition"],
        "unique": ["metric"],
        "not_null": ["metric", "label", "definition"],
    },
    {
        "file": "price_indices/statsnz_quarterly.csv",
        "columns": ["series_ref", "series", "period", "value"],
        "unique": ["series_ref", "period"],
        "fresh": {"column": "period", "max_age_months": 9},
    },
    {
        "file": "pricing/tariffs_RY27_residential.csv",
        "columns": ["tariff_id", "edb_id_name", "fixed_per_day"],
        "unique": ["tariff_id"],
        "coverage": {"column": "edb_id_name", "at_least": 28},
        "ranges": {"fixed_per_day": (0, 10)},
    },
    {
        "file": "pricing/annual_charge_8000kWh_RY27.csv",
        "columns": ["tariff_id", "edb_id_name", "total_gross", "cents_per_kwh_gross"],
        "unique": ["tariff_id"],
        "ranges": {"total_gross": (300, 8000), "cents_per_kwh_gross": (3, 100), "fixed_share": (0, 1)},
    },
    {
        "file": "community/council_community_measures.csv",
        "columns": ["council", "population", "households", "dwellings", "median_household_income"],
        "unique": ["council"],
        "rows": (60, 75),
        "ranges": {"pct_*": PCT},
        "total_row": {"column": "council", "label": "New Zealand", "sum_columns": ["population", "households", "dwellings"],
                      "tolerance_pct": 0.5},
    },
    {
        "file": "community/council_gdp.csv",
        "columns": ["council", "year", "gdp_m", "gdp_per_capita"],
        "unique": ["council"],
        "ranges": {"gdp_m": (1, 1_000_000), "share_*": PCT},
        "total_row": {"column": "council", "label": "New Zealand", "sum_columns": ["gdp_m"], "tolerance_pct": 2},
    },
]

TABLES += [
    {
        "file": "pricing/qsdep_prices.csv",
        "columns": ["town", "date", "component", "c_per_kwh_incl_gst"],
        "unique": ["town", "date", "component"],
        "ranges": {"c_per_kwh_incl_gst": (0, 150)},
        "coverage": {"column": "town", "at_least": 40},
        "fresh": {"column": "date", "max_age_months": 8},
    },
    {
        "file": "pricing/qsdep_town_map.csv",
        "columns": ["town", "qsdep_lines_company", "edb_id_name", "tariff_id"],
        "unique": ["town"],
        "not_null": ["edb_id_name", "tariff_id"],
        "coverage": {"column": "edb_id_name", "at_least": 28},
    },
]

MANIFESTS = [
    {"manifest": "geospatial/comcom/manifest.csv", "file_column": "file", "sha_column": "sha256",
     "base": "geospatial/comcom"},
    {"manifest": "community/census2023/manifest.csv", "file_column": "file", "sha_column": "sha256"},
    {"manifest": "community/mtagdp/manifest.csv", "file_column": "file", "sha_column": "sha256"},
    {"manifest": "pricing/qsdep/manifest.csv", "file_column": "file", "sha_column": "sha256", "base": "pricing/qsdep"},
]


def every_metric_defined(ok, warn, err, load, resolve):
    """Every metric column in the metric library has a definition."""
    wide = load("edb_metrics_wide.csv")
    defs = set(load("metric_definitions.csv")["metric"])
    undefined = [c for c in wide.columns if c not in ("edb", "yr") and c not in defs]
    if undefined:
        err("edb_metrics_wide.csv", "definitions", f"no definition for: {', '.join(undefined)}")
    else:
        ok("edb_metrics_wide.csv", "definitions", "every metric has a definition")


def pricing_covers_active_edbs(ok, warn, err, load, resolve):
    """Every active EDB in the pricing source register has an annual charge row."""
    src = load("pricing/sources.csv")
    active = set(src.loc[src["status"] == "active", "edb_id_name"])
    have = set(load("pricing/annual_charge_8000kWh_RY27.csv")["edb_id_name"])
    gap = sorted(active - have)
    (err if gap else ok)("pricing/annual_charge_8000kWh_RY27.csv", "coverage",
                         f"no annual charge for: {', '.join(gap)}" if gap else f"all {len(active)} active EDBs priced")


def qsdep_crosscheck(ok, warn, err, load, resolve):
    """Our schedule-based lines charges against MBIE's QSDEP lines component.

    For RY27 MBIE uses low fixed charge tariffs and we use standard ones, so our
    figures run above MBIE's by a typical margin. A town is flagged when its gap
    is more than 15 points from the median gap. From RY28 (low fixed charge
    regulations ended) a plain 10% limit should replace this.
    """
    f = resolve("pricing/qsdep_crosscheck_RY*.csv")
    if not f:
        warn("pricing/qsdep_crosscheck_RY27.csv", "cross-check", "no cross-check file")
        return
    c = load(f).dropna(subset=["gap_pct"])
    med = c.gap_pct.median()
    odd = c[(c.gap_pct - med).abs() > 15]
    for _, r in odd.iterrows():
        warn(f, "QSDEP cross-check", f"{r.town} ({r.tariff_id}): ours ${r.schedule_lines_annual_excl_gst:,.0f} vs "
                                     f"MBIE ${r.qsdep_lines_annual_excl_gst:,.0f} ({r.gap_pct:+.0f}%, median gap {med:+.0f}%)")
    if odd.empty:
        ok(f, "QSDEP cross-check", f"all {len(c)} towns within 15 points of the median gap ({med:+.0f}%)")


CUSTOM = [every_metric_defined, pricing_covers_active_edbs, qsdep_crosscheck]

# Files a release bundles for approved pages (dashboard-ready outputs, not raw sources)
BUNDLE = [
    "edb_metrics_wide.csv",
    "metric_definitions.csv",
    "peer_groups.csv",
    "price_indices/statsnz_quarterly.csv",
    "pricing/annual_charge_8000kWh_RY27.csv",
    "pricing/tariffs_RY27_residential.csv",
    "pricing/tou_band_summary_RY27.csv",
    "community/council_community_measures.csv",
    "community/council_gdp.csv",
    "pricing/qsdep_prices.csv",
    "pricing/qsdep_town_map.csv",
    "pricing/qsdep_crosscheck_RY27.csv",
    "dashboard/*.csv",
]
