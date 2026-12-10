"""Structural peer screen for an EDB (default: The Lines Company).

Usage: python peer_screen.py <edb_metrics_wide.csv> [outdir] [--base 2024 2026] [--edb "The Lines Company"]

Rebuild the metric library with build_metrics.py first and point this at the rebuilt file.
Applies the screening rules in peer_groups.md, then runs two cross-checks (nearest
neighbours and k-means) and compares the rule result with peer_groups.csv.
Writes peer_screen_results.csv to outdir. Definition and rationale: peer_groups.md.
"""
import sys, os, argparse
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("metrics")
ap.add_argument("outdir", nargs="?", default=".")
ap.add_argument("--base", nargs=2, type=int, default=[2024, 2026])
ap.add_argument("--edb", default="The Lines Company")
a = ap.parse_args()

# Screening rules (see peer_groups.md). Scale band is set relative to the focal EDB.
MAX_DENSITY = 9.0        # ICPs per circuit km
MIN_OH_SHARE = 0.75      # overhead km / total circuit km
SCALE_BAND = (0.5, 2.0)  # geometric mean of ICPs and km, as a multiple of the focal EDB
MAX_KW_PER_KM = 30.0     # max coincident demand (kW) per circuit km
MAX_ICP_GROWTH = 0.02    # ICP CAGR over GROWTH_YEARS to the end of the base period
GROWTH_YEARS = 7
# Amalgamated EDBs: use the combined series, drop the parts
DROP = ["Network Tasman", "Nelson Electricity"]

w_all = pd.read_csv(a.metrics)
w_all = w_all[~w_all.edb.isin(DROP)]
w = w_all[w_all.yr.between(*a.base)]
cols = ["icps_avg", "circuit_km", "overhead_km", "max_demand_mw"]
yrs = w.groupby("edb").yr.nunique()
b = w.groupby("edb")[cols].mean()
b["base_years"] = yrs
b["density"] = b.icps_avg / b.circuit_km
b["scale"] = np.sqrt(b.icps_avg * b.circuit_km)
b["oh_share"] = b.overhead_km / b.circuit_km
b["kw_per_km"] = b.max_demand_mw * 1000 / b.circuit_km
icp = w_all.pivot_table(index="edb", columns="yr", values="icps_avg")
y1, y0 = a.base[1], a.base[1] - GROWTH_YEARS
b["icp_growth"] = (icp[y1] / icp[y0]) ** (1 / GROWTH_YEARS) - 1

f = b.loc[a.edb]
lo, hi = f.scale * SCALE_BAND[0], f.scale * SCALE_BAND[1]
b["r_density"] = b.density <= MAX_DENSITY
b["r_overhead"] = b.oh_share >= MIN_OH_SHARE
b["r_scale"] = b.scale.between(lo, hi)
b["r_demand"] = b.kw_per_km <= MAX_KW_PER_KM
b["r_growth"] = b.icp_growth <= MAX_ICP_GROWTH
b["rule_peer"] = b[["r_density", "r_overhead", "r_scale", "r_demand", "r_growth"]].all(axis=1) & (b.index != a.edb)

# Cross-checks on standardised variables (density, scale, demand logged)
X = pd.DataFrame({"ld": np.log(b.density), "ls": np.log(b.scale),
                  "oh": b.oh_share, "lkw": np.log(b.kw_per_km)}).dropna()
Z = ((X - X.mean()) / X.std(ddof=0)).values
i0 = list(X.index).index(a.edb)
b["nn_distance"] = pd.Series(np.sqrt(((Z - Z[i0]) ** 2).sum(1)), index=X.index)
b["nn_rank"] = b.nn_distance.rank(method="min") - 1  # focal EDB = 0

def kmeans(Z, k, seed, iters=100):
    rng = np.random.default_rng(seed)
    C = Z[rng.choice(len(Z), 1)]
    for _ in range(1, k):  # k-means++ initialisation
        d = ((Z[:, None] - C[None]) ** 2).sum(-1).min(1)
        C = np.vstack([C, Z[rng.choice(len(Z), p=d / d.sum())]])
    for _ in range(iters):
        lab = ((Z[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        newC = np.array([Z[lab == j].mean(0) if (lab == j).any() else C[j] for j in range(k)])
        if np.allclose(newC, C): break
        C = newC
    return lab, ((Z - C[lab]) ** 2).sum()

for k in (4, 5, 6):
    hits = np.zeros(len(Z))
    for s in range(20):  # best of 10 restarts, repeated over 20 seeds
        lab = min((kmeans(Z, k, s * 100 + r) for r in range(10)), key=lambda t: t[1])[0]
        hits += lab == lab[i0]
    b[f"km{k}_share"] = pd.Series(hits / 20, index=X.index)

# Compare with the agreed group
pg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "peer_groups.csv")
if os.path.exists(pg):
    g = pd.read_csv(pg)
    agreed = set(g[(g.focal_edb == a.edb) & (g.group == "default")].edb)
    ruled = set(b[b.rule_peer].index)
    if agreed and agreed != ruled:
        print(f"WARNING: rules now give a different group from peer_groups.csv. "
              f"Added: {sorted(ruled - agreed)}  Dropped: {sorted(agreed - ruled)}. "
              f"Membership changes only at review (peer_groups.md).")
    elif agreed:
        print("Rule result matches the agreed default group in peer_groups.csv.")

out = b.drop(columns=cols).sort_values("nn_distance")
os.makedirs(a.outdir, exist_ok=True)
out.round(4).to_csv(os.path.join(a.outdir, "peer_screen_results.csv"))
print(f"Base RY{a.base[0]}-RY{a.base[1]}, focal {a.edb}; scale band {lo:,.0f}-{hi:,.0f}")
print(out[["density", "scale", "oh_share", "kw_per_km", "icp_growth", "rule_peer", "nn_rank",
           "km4_share", "km5_share", "km6_share"]].head(12).round(2).to_string())
