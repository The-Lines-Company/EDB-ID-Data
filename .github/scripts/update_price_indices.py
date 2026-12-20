"""Update the Stats NZ price indices used across the repo from Stats NZ's release CSV files
(https://www.stats.govt.nz/large-datasets/csv-files-for-download/). No API key needed.

Writes:
  price_indices/statsnz_quarterly.csv   long table: series_ref, series, period (YYYYQn), value
  dashboard/price_indices_march.csv     March-quarter CPI, LCI and PPI by year from 2013, for the opex dashboard
  cgpi_quarterly.csv, cgpi_quarterly_all_groups.csv, cgpi_quarterly_electricity_distribution.csv
                                        same layout as before (Infoshare style), refreshed
Prints a report to $PR_BODY (if set) and sets new=true in $GITHUB_OUTPUT when anything changed.
Stops without writing if a series is missing or an already-published value moves by more than 2%.
"""
import os, re, io, csv, sys, html, zipfile, requests, pandas as pd

H = {"User-Agent": "TLC nz-edb-comparison (github.com/The-Lines-Company/nz-edb-comparison)"}
PAGE = "https://www.stats.govt.nz/large-datasets/csv-files-for-download/"
SERIES = {  # ref: (release file pattern, description)
    "CPIQ.SE9A":      ("consumers-price-index.*index-numbers", "CPI all groups (June 2017 qtr = 1000)"),
    "LCIQ.SG53Z9":    ("labour-market-statistics", "LCI all sectors, all salary and wage rates (June 2009 qtr = 1000)"),
    "PPIQ.SQN900000": ("business-price-indexes", "PPI inputs, all industries (Dec 2010 qtr = 1000)"),
    "CEPQ.S611":      ("business-price-indexes", "CGPI all groups (Sept 2022 qtr = 1000)"),
    "CEPQ.S611031E":  ("business-price-indexes", "CGPI energy generation, transmission and distribution works (Sept 2022 qtr = 1000)"),
}
# Lower-level CGPI series, found by title (may not be in the public CSV)
LOWER = {"Construction of Electricity Distribution Lines": None, "Electricity distribution and control apparatus": None}
report = []
def say(s=""): report.append(s); print(s)
def finish(new):
    if os.environ.get("PR_BODY"): open(os.environ["PR_BODY"], "w").write("\n".join(report) + "\n")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh: fh.write(f"new={'true' if new else 'false'}\n")
def fail(msg):
    say(f"\n**Stopped:** {msg}"); finish(False); sys.exit(1)

page = html.unescape(requests.get(PAGE, headers=H, timeout=120).text).replace("\\/", "/")
links = sorted(set(re.findall(r"(/assets/Uploads/[^\"'\s<>]+?\.(?:csv|zip))", page)))
cache = {}
def files_for(pat):
    if pat in cache: return cache[pat]
    cand = [l for l in links if re.search(pat, l, re.I)]
    if not cand: fail(f"no release file matching '{pat}' on {PAGE}")
    url = "https://www.stats.govt.nz" + cand[0]
    d = requests.get(url, headers=H, timeout=300); d.raise_for_status()
    if d.content[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(d.content))
        fs = {n: z.read(n).decode("utf-8-sig", "replace") for n in z.namelist() if n.lower().endswith(".csv")}
    else:
        fs = {url: d.content.decode("utf-8-sig", "replace")}
    cache[pat] = (url, fs); return cache[pat]

def num(v):
    try: return float(v)
    except (TypeError, ValueError): return None  # 'NA', blanks and suppressed values
rows, sources = [], {}
for ref, (pat, desc) in SERIES.items():
    url, fs = files_for(pat); got = 0
    for n, t in fs.items():
        if ref not in t: continue
        for r in csv.DictReader(io.StringIO(t)):
            if r.get("Series_reference") == ref and num(r.get("Data_value")) is not None:
                rows.append((ref, desc, r["Period"], num(r["Data_value"]))); got += 1
    if not got: fail(f"series {ref} ({desc}) not found in {url}")
    sources[ref] = url
url, fs = files_for("business-price-indexes")
for n, t in fs.items():
    for r in csv.DictReader(io.StringIO(t)):
        title = " ".join(v for k, v in r.items() if k and k.startswith("Series_title") and v)
        for name in LOWER:
            if name.lower() in title.lower() and r.get("Series_reference", "").startswith("CEPQ") and num(r.get("Data_value")) is not None:
                LOWER[name] = r["Series_reference"]
                rows.append((r["Series_reference"], f"CGPI {name} (Sept 2022 qtr = 1000)", r["Period"], num(r["Data_value"])))

def q(p):  # 2026.03 -> 2026Q1
    y, m = p.split("."); return f"{y}Q{int(m)//3}"
df = pd.DataFrame(rows, columns=["series_ref", "series", "period", "value"]).drop_duplicates(["series_ref", "period"])
df["period"] = df.period.map(q)
df = df.sort_values(["series_ref", "period"]).reset_index(drop=True)

# Check against what is already held: published values should not move by more than 2%
changed_hist = []
old_path = "price_indices/statsnz_quarterly.csv"
if os.path.exists(old_path):
    old = pd.read_csv(old_path)
    m = old.merge(df, on=["series_ref", "period"], suffixes=("_old", ""))
    big = m[(m.value / m.value_old - 1).abs() > 0.02]
    if len(big): fail("published values moved by more than 2%:\n" + big.head(20).to_string(index=False))
    small = m[(m.value / m.value_old - 1).abs() > 1e-9]
    changed_hist = small[["series_ref", "period", "value_old", "value"]].values.tolist()
    added = df.merge(old[["series_ref", "period"]], how="left", indicator=True).query("_merge == 'left_only'")
else:
    added = df

os.makedirs("price_indices", exist_ok=True); os.makedirs("dashboard", exist_ok=True)
df.to_csv(old_path, index=False, float_format="%.6f")

# Dashboard file: March quarter by year from 2013
def mar(ref):
    s = df[(df.series_ref == ref) & df.period.str.endswith("Q1")]
    return {int(p[:4]): v for p, v in zip(s.period, s.value)}
cpi, lci, ppi = mar("CPIQ.SE9A"), mar("LCIQ.SG53Z9"), mar("PPIQ.SQN900000")
yrs = [y for y in sorted(cpi) if y >= 2013]
pd.DataFrame({"yr": yrs, "cpi_mar": [cpi.get(y) for y in yrs], "lci_mar": [lci.get(y) for y in yrs],
              "ppi_inputs_mar": [ppi.get(y) for y in yrs]}).to_csv("dashboard/price_indices_march.csv", index=False)

# CGPI files in their existing Infoshare-style layout
def infoshare(path, title, cols):
    lines = [f'"{title} (Qrtly-Mar/Jun/Sep/Dec)"' + ',""' * len(cols), '""' + "".join(f',"{c}"' for c, _ in cols)]
    per = sorted(set().union(*[set(df[df.series_ref == r].period) for _, r in cols]))
    for p in per:
        vals = []
        for _, r in cols:
            v = df[(df.series_ref == r) & (df.period == p)].value
            vals.append(f"{v.iloc[0]:.6f}" if len(v) else "")
        lines.append(f'"{p}",' + ",".join(vals))
    lines.append(f'"Source: Stats NZ release CSV files, series {", ".join(r for _, r in cols)}"')
    open(path, "w").write("\n".join(lines) + "\n")
infoshare("cgpi_quarterly.csv", "Price Index published level of capital goods (Base: September quar 2022 = 1000)",
          [("Energy Generation, Transmission, and Distribution Works", "CEPQ.S611031E")])
infoshare("cgpi_quarterly_all_groups.csv", "Price Index all groups of capital goods (Base: September quarter 2022 = 1000)",
          [("All Groups", "CEPQ.S611")])
if all(LOWER.values()):
    infoshare("cgpi_quarterly_electricity_distribution.csv", "Price Index lower level of capital goods (Base: September quarter 2022 = 1000)",
              [(n, r) for n, r in LOWER.items()])
lower_note = ("refreshed" if all(LOWER.values()) else
              "not in Stats NZ's public CSV files, so `cgpi_quarterly_electricity_distribution.csv` is left as it is (update from Infoshare by hand)")

say("## Stats NZ price indices update\n")
say("Automated update from Stats NZ's release CSV files. Merged automatically once its checks pass.\n")
say("| Series | Latest |\n|---|---|")
for ref in list(SERIES) + [r for r in LOWER.values() if r]:
    s = df[df.series_ref == ref]
    say(f"| {s.series.iloc[0]} (`{ref}`) | {s.period.iloc[-1]} = {s.value.iloc[-1]:g} |")
say(f"\nNew observations: {len(added)}. Revised observations: {len(changed_hist)}.")
for r in changed_hist[:30]: say(f"- {r[0]} {r[1]}: {r[2]:g} to {r[3]:g}")
say(f"\nLower-level CGPI (electricity distribution lines; control apparatus): {lower_note}.")
say("\nSources: " + "; ".join(sorted(set(sources.values()))))
finish(True)
