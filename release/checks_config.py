"""Release checks for nz-edb-comparison (public). Used by release/checks.py.

Each TABLES entry checks one file (the last match if the name has a wildcard).
Keys: columns (must exist), rows (min, max), unique (key columns), ranges
({column or prefix*: (min, max)}), not_null, coverage (distinct values, optionally
in the latest period), yoy_jump (warn on year-on-year moves), total_row (parts
should add up to a total row), fresh (warn when the latest period is old).
"""

import pandas as pd

REPO = "nz-edb-comparison"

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
        "file": "dpp/compliance_documents.csv",
        "columns": ["edb_id_name", "ry", "statement", "regime", "url", "status", "listing_page"],
        "unique": ["edb_id_name", "ry", "statement"],
        "not_null": ["edb_id_name", "ry", "statement", "status"],
        "ranges": {"ry": (2025, 2030)},
    },
    {
        "file": "dpp/dpp_compliance.csv",
        "columns": ["edb_id_name", "ry", "regime", "unplanned_saidi_assessed", "unplanned_saifi_assessed", "unplanned_saidi_limit", "unplanned_saifi_limit", "pages", "source_url"],
        "unique": ["edb_id_name", "ry"],
        "not_null": ["edb_id_name", "ry", "regime", "unplanned_saidi_assessed", "unplanned_saifi_assessed", "pages"],
        "ranges": {"ry": (2025, 2030), "unplanned_saidi_assessed": (0, 800), "unplanned_saifi_assessed": (0, 10)},
    },
    {
        "file": "dpp/dpp4_edbs.csv",
        "columns": ["edb_id_name", "dpp4_name", "regulation", "dpp4_from"],
        "unique": ["edb_id_name"],
        "not_null": ["edb_id_name", "dpp4_name", "regulation", "dpp4_from"],
        "ranges": {"dpp4_from": (2026, 2030)},
    },
    {
        "file": "dpp/dpp4_quality.csv",
        "columns": ["edb_id_name", "unplanned_saidi_limit", "unplanned_saifi_limit", "unplanned_saidi_target", "planned_saidi_accum_limit_5yr", "url"],
        "unique": ["edb_id_name"],
        "not_null": ["edb_id_name", "unplanned_saidi_limit", "unplanned_saifi_limit", "unplanned_saidi_target", "incentive_rate_per_min"],
        "ranges": {"unplanned_saidi_limit": (10, 600), "unplanned_saifi_limit": (0.2, 8), "unplanned_saidi_target": (5, 500)},
    },
    {
        "file": "dpp/dpp4_revenue.csv",
        "columns": ["edb_id_name", "fnar_first_year_000", "x_factor_pct", "url"],
        "unique": ["edb_id_name"],
        "not_null": ["edb_id_name", "fnar_first_year_000", "x_factor_pct"],
        "ranges": {"x_factor_pct": (-20, 5), "fnar_first_year_000": (5000, 1000000)},
    },
    {
        "file": "dpp/dpp4_allowances.csv",
        "columns": ["edb_id_name", "ry", "forecast_opex_nominal_000", "forecast_vca_nominal_000"],
        "unique": ["edb_id_name", "ry"],
        "not_null": ["edb_id_name", "ry"],
        "ranges": {"ry": (2026, 2030), "forecast_opex_nominal_000": (1000, 500000), "forecast_vca_nominal_000": (1000, 600000)},
    },
    {
        "file": "dpp/dpp4_progress.csv",
        "columns": ["edb_id_name", "ry", "opex_actual_000", "opex_allowance_000", "saidi_c_raw", "unplanned_saidi_limit"],
        "unique": ["edb_id_name", "ry"],
        "not_null": ["edb_id_name", "ry", "opex_allowance_000"],
        "ranges": {"opex_vs_allowance_pct": (-60, 100), "opex_real_vs_allowance_pct": (-60, 100)},
    },
    {
        "file": "price_indices/dpp4_inflators.csv",
        "columns": ["ry", "opex_index_actual", "capex_index_actual", "opex_index_decision"],
        "unique": ["ry"],
        "not_null": ["ry"],
        "ranges": {"opex_index_actual": (0.3, 1.5), "capex_index_actual": (0.3, 1.5), "opex_index_decision": (0.3, 1.5)},
    },
    {
        "file": "price_indices/dpp4_comcom_inflators.csv",
        "columns": ["ry", "opex_index_comcom", "capex_index_comcom"],
        "unique": ["ry"],
        "not_null": ["ry", "opex_index_comcom", "capex_index_comcom"],
    },
    {
        "file": "dpp/opex_capex_paths.csv",
        "columns": ["edb_id_name", "ry", "opex_000", "opex_2024_000", "opex_allowance_000", "opex_allowance_2024_000"],
        "unique": ["edb_id_name", "ry"],
        "not_null": ["edb_id_name", "ry"],
    },
    {
        "file": "annual_reports/ownership.csv",
        "columns": ["edb_id_name", "owner_name", "owner_type", "share_pct", "period_from", "period_to", "source_url"],
        "unique": ["edb_id_name", "owner_name", "period_from"],
        "not_null": ["edb_id_name", "owner_name", "owner_type", "share_pct"],
        "ranges": {"share_pct": PCT},
    },
    {
        "file": "annual_reports/documents.csv",
        "columns": ["entity_name", "entity_role", "edb_id_name", "fy", "doc_type", "url", "status"],
        "unique": ["entity_name", "fy"],
        "not_null": ["entity_name", "entity_role", "edb_id_name", "fy", "status"],
        "ranges": {"fy": (2024, 2026)},
    },
    {
        "file": "annual_reports/metrics_long.csv",
        "columns": ["edb_id_name", "fy", "metric", "value", "basis", "source_file", "page", "label_in_report"],
        "unique": ["edb_id_name", "fy", "metric", "basis"],
        "not_null": ["edb_id_name", "fy", "metric", "value", "source_file"],
        "ranges": {"fy": (2024, 2026)},
    },
    {
        "file": "annual_reports/ar_metrics_wide.csv",
        "columns": ["edb_id_name", "fy", "basis", "discount_per_icp", "gearing_pct"],
        "unique": ["edb_id_name", "fy", "basis"],
        "ranges": {"discount_per_icp": (0, 1000), "discount_pct_of_lines_rev": (0, 30), "gearing_pct": (-100, 90),
                   "equity_to_assets_pct": (5, 100)},  # Powerco carries shareholder loans outside equity (about 10%)
    },
    {
        "file": "community/council_community_measures.csv",
        "columns": ["council", "population", "households", "dwellings", "median_household_income", "pct_population_nzdep_9_10"],
        "unique": ["council"],
        "rows": (60, 75),
        "ranges": {"pct_*": PCT},
        "total_row": {"column": "council", "label": "New Zealand", "sum_columns": ["population", "households", "dwellings"],
                      "tolerance_pct": 0.5},
    },
    {
        "file": "community/network/sa1_2023_to_edb.csv",
        "columns": ["sa1", "edb", "flag", "primary_share", "population", "households", "dwellings"],
        "rows": (33164, 33164),
        "unique": ["sa1"],
        "ranges": {"primary_share": (0, 1), "covered_share": (0, 1)},
    },
    {
        "file": "community/network/edb_community_measures.csv",
        "columns": ["edb", "population", "households", "dwellings", "pct_empty", "median_household_income",
                    "pct_population_nzdep_9_10"],
        "unique": ["edb"],
        "rows": (30, 32),
        "ranges": {"pct_*": PCT},
        "total_row": {"column": "edb", "label": "NZ (all EDBs)", "sum_columns": ["population", "households", "dwellings"],
                      "tolerance_pct": 0.5},
    },
    {
        "file": "community/network/edb_council_community_measures.csv",
        "columns": ["edb", "council", "population", "households"],
        "unique": ["edb", "council"],
        "ranges": {"pct_*": PCT},
    },
    {
        "file": "community/network/edb_gdp_estimate.csv",
        "columns": ["edb", "gdp_m_est", "gdp_per_resident_est"],
        "unique": ["edb"],
        "ranges": {"gdp_m_est": (1, 500_000), "gdp_per_resident_est": (10_000, 300_000)},
    },
    {
        "file": "community/network/edb_community_measures_definitions.csv",
        "columns": ["column", "definition", "base", "caveat"],
        "unique": ["column"],
        "not_null": ["column", "definition"],
    },
    {
        "file": "governance/source_register.csv",
        "columns": ["dataset", "repo", "path", "publisher", "licence", "publication", "refresh", "owner"],
        "unique": ["dataset"],
        "not_null": ["dataset", "repo", "licence", "publication", "owner"],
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
    {
        "file": "comcom_groupings.csv",
        "columns": ["edb_id_name", "scheme", "group", "group_order", "source", "data_year", "as_at", "assigned_by"],
        "unique": ["edb_id_name", "scheme", "data_year"],
        "not_null": ["edb_id_name", "scheme", "group", "group_order", "source", "data_year", "as_at", "assigned_by"],
    },
]

MANIFESTS = [
    {"manifest": "geospatial/comcom/manifest.csv", "file_column": "file", "sha_column": "sha256",
     "base": "geospatial/comcom"},
    {"manifest": "community/census2023/manifest.csv", "file_column": "file", "sha_column": "sha256"},
    {"manifest": "community/mtagdp/manifest.csv", "file_column": "file", "sha_column": "sha256"},
    {"manifest": "pricing/qsdep/manifest.csv", "file_column": "file", "sha_column": "sha256", "base": "pricing/qsdep"},
    {"manifest": "geospatial/ena/manifest.csv", "file_column": "file", "sha_column": "sha256"},
    {"manifest": "community/nzdep/manifest.csv", "file_column": "file", "sha_column": "sha256"},
]


def council_split_adds_up(ok, warn, err, load, resolve):
    """Each EDB's council slices add up to its network total."""
    f = "community/network/edb_council_community_measures.csv"
    ec = load(f).groupby("edb")[["households", "population"]].sum()
    e = load("community/network/edb_community_measures.csv").set_index("edb")
    bad = [f"{edb} {c} {r[c]:,.0f} vs {e.loc[edb, c]:,.0f}" for edb, r in ec.iterrows() if edb in e.index
           for c in ("households", "population") if abs(r[c] - e.loc[edb, c]) > 1]
    (err if bad else ok)(f, "adds up to network totals", "; ".join(bad[:5]) if bad else f"{len(ec)} networks match")


def concordance_flags_valid(ok, warn, err, load, resolve):
    """Concordance flags are one of the four known values."""
    f = "community/network/sa1_2023_to_edb.csv"
    extra = set(load(f)["flag"].dropna()) - {"clean", "split", "mostly_outside", "outside_all"}
    (err if extra else ok)(f, "flags", f"unknown flags: {extra}" if extra else "")


def register_covers_repo_data(ok, warn, err, load, resolve):
    """Every data folder or file in this repo appears in the source register."""
    paths = " ".join(load("governance/source_register.csv")["path"].astype(str))
    expect = ["geospatial/ena", "community/nzdep", "community/network", "EDB_ID_Full_", "geospatial/comcom",
              "price_indices/", "pricing/", "community/census2023", "community/mtagdp", "im_standard_lives.csv"]
    missing = [p for p in expect if p not in paths]
    (warn if missing else ok)("governance/source_register.csv", "coverage",
                              f"not in register: {', '.join(missing)}" if missing else "all known data paths registered")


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


def ar_metrics_identity(ok, warn, err, load, resolve):
    """Annual report figures: total assets equal liabilities plus equity, and every figure has a page or a note."""
    m = load("annual_reports/metrics_long.csv")
    w = m.pivot_table(index=["edb_id_name", "fy", "basis"], columns="metric", values="value", aggfunc="first")
    x = w.dropna(subset=["total_assets", "total_liabilities", "total_equity"])
    gap = (x["total_assets"] - x["total_liabilities"] - x["total_equity"]).abs()
    bad = gap[gap > 2]
    for k, g in bad.items():
        err("annual_reports/metrics_long.csv", "balance sheet", f"{k}: assets differ from liabilities plus equity by {g:,.0f}")
    nosrc = m[m["page"].isna() & m["note"].isna()]
    for _, r in nosrc.iterrows():
        err("annual_reports/metrics_long.csv", "source", f"{r.edb_id_name} FY{r.fy} {r.metric}: no page and no note")
    if bad.empty and nosrc.empty:
        ok("annual_reports/metrics_long.csv", "balance sheet", f"{len(x)} balance sheets add up; every figure sourced")


def annual_report_register(ok, warn, err, load, resolve):
    """Every EDB has current owners adding to 100%, and the document register covers FY24-26."""
    own = load("annual_reports/ownership.csv")
    edbs = set(load("pricing/sources.csv")["edb_id_name"])
    cur = own[own["period_to"].isna()]
    missing = sorted(edbs - set(cur["edb_id_name"]))
    if missing:
        err("annual_reports/ownership.csv", "coverage", f"no current owner for: {', '.join(missing)}")
    shares = cur.groupby("edb_id_name")["share_pct"].sum()
    off = shares[(shares - 100).abs() > 0.1]
    for edb, s in off.items():
        err("annual_reports/ownership.csv", "shares", f"{edb}: current shares add to {s:g}%")
    if not missing and off.empty:
        ok("annual_reports/ownership.csv", "coverage", f"all {len(edbs)} EDBs have owners adding to 100%")
    docs = load("annual_reports/documents.csv")
    nets = docs[docs["entity_role"] == "network"]
    gap = sorted(edbs - set(nets["edb_id_name"]))
    if gap:
        err("annual_reports/documents.csv", "coverage", f"no document rows for: {', '.join(gap)}")
    todo = docs[docs["status"] == "to_find"]
    (warn if len(todo) else ok)("annual_reports/documents.csv", "links",
                                f"{len(todo)} of {len(docs)} documents still to find" if len(todo)
                                else f"all {len(docs)} documents found")


def comcom_groupings_complete(ok, warn, err, load, resolve):
    """Each Commerce Commission grouping scheme covers every EDB in the metrics file, once, for the latest data year."""
    g = load("comcom_groupings.csv")
    g = g[g["data_year"] == g["data_year"].max()]
    edbs = set(load("edb_metrics_wide.csv")["edb"])
    for scheme, rows in g.groupby("scheme"):
        gap = sorted(edbs - set(rows["edb_id_name"]))
        extra = sorted(set(rows["edb_id_name"]) - edbs)
        if gap or extra:
            err("comcom_groupings.csv", scheme, f"missing: {', '.join(gap) or 'none'}; unknown names: {', '.join(extra) or 'none'}")
        else:
            ok("comcom_groupings.csv", scheme, f"all {len(edbs)} EDB series grouped ({rows['group'].nunique()} groups)")
    old = pd.Timestamp.today() - pd.Timestamp(g["as_at"].max())
    if old.days > 400:
        warn("comcom_groupings.csv", "fresh", f"groupings taken {old.days} days ago; recheck the PAT for a newer data year")
    reg = g[g["scheme"] == "Regulation type"].set_index("edb_id_name")["group"]
    dpp = set(load("dpp/dpp4_edbs.csv")["edb_id_name"])
    pq = set(reg[reg == "Price-quality regulated"].index) - {"Network Tasman", "Nelson Electricity"}
    diff = sorted(pq ^ dpp)
    (warn if diff else ok)("comcom_groupings.csv", "regulation vs DPP4",
                           f"differs from dpp/dpp4_edbs.csv for: {', '.join(diff)}" if diff
                           else "price-quality regulated EDBs match dpp/dpp4_edbs.csv")


CUSTOM = [council_split_adds_up, concordance_flags_valid, register_covers_repo_data, comcom_groupings_complete, every_metric_defined, pricing_covers_active_edbs, qsdep_crosscheck, annual_report_register, ar_metrics_identity]

# Files a release bundles for approved pages (dashboard-ready outputs, not raw sources)
BUNDLE = [
    "comcom_groupings.csv",
    "dpp/dpp4_edbs.csv",
    "dpp/dpp4_quality.csv",
    "dpp/dpp4_revenue.csv",
    "dpp/dpp4_allowances.csv",
    "dpp/dpp4_progress.csv",
    "dpp/opex_capex_paths.csv",
    "price_indices/dpp4_inflators.csv",
    "price_indices/dpp4_comcom_inflators.csv",
    "edb_metrics_wide.csv",
    "metric_definitions.csv",
    "peer_groups.csv",
    "price_indices/statsnz_quarterly.csv",
    "pricing/annual_charge_8000kWh_RY27.csv",
    "pricing/net_cost_8000kWh_RY27.csv",
    "pricing/tariffs_RY27_residential.csv",
    "pricing/tou_band_summary_RY27.csv",
    "community/council_community_measures.csv",
    "community/network/edb_community_measures.csv",
    "community/network/edb_community_measures_definitions.csv",
    "community/network/edb_council_community_measures.csv",
    "community/network/edb_gdp_estimate.csv",
    "community/network/edb_council_gdp_estimate.csv",
    "governance/source_register.csv",
    "community/council_gdp.csv",
    "pricing/qsdep_prices.csv",
    "pricing/qsdep_town_map.csv",
    "pricing/qsdep_crosscheck_RY27.csv",
    "annual_reports/ownership.csv",
    "annual_reports/metrics_long.csv",
    "annual_reports/ar_metrics_wide.csv",
    "dashboard/*.csv",
]
