"""Extract DPP4 figures from the consolidated determination text.

Input: pdftotext -layout of 'Electricity Distribution Services Default Price-Quality Path
Determination 2025, consolidated as at 23 November 2026' (EDB-Regulatory-raw/docs/DPP4/).
Outputs (in dpp/): dpp4_edbs.csv, dpp4_revenue.csv, dpp4_quality.csv, dpp4_allowances.csv.
Each table is parsed by EDB and checked for the expected number of values; any mismatch stops the run.
Usage: extract_dpp4.py <determination.txt>
"""
import csv, re, sys
from pathlib import Path

OUT = Path(__file__).parent
SRC = "Electricity Distribution Services Default Price-Quality Path Determination 2025, consolidated as at 23 November 2026"
URL = ("https://www.comcom.govt.nz/assets/Documents/2025-2030-electricity-default-price-quality-path/"
       "Electricity-Distribution-Services-Default-Price-Quality-Path-Determination-2025-consolidated-as-at-23-November-2026.pdf")
# (key phrase in the determination, legal name, name in the ID data)
EDBS = [("Alpine Energy", "Alpine Energy Limited", "Alpine Energy"),
        ("Aurora Energy", "Aurora Energy Limited", "Aurora Energy"),
        ("Electricity Ashburton", "Electricity Ashburton Limited", "EA Networks"),
        ("Electricity Invercargill", "Electricity Invercargill Limited", "Electricity Invercargill"),
        ("Firstlight Network", "Firstlight Network Limited", "Firstlight Network"),
        ("Horizon Energy", "Horizon Energy Distribution Limited", "Horizon Networks"),
        ("Network Tasman", "Network Tasman Limited", "Network Tasman (incl. Nelson)"),
        ("Orion New", "Orion New Zealand Limited", "Orion NZ"),
        ("OtagoNet Joint", "OtagoNet Joint Venture", "OtagoNet"),
        ("Powerco", "Powerco Limited", "Powerco"),
        ("The Lines", "The Lines Company Limited", "The Lines Company"),
        ("Top Energy", "Top Energy Limited", "Top Energy"),
        ("Unison Networks", "Unison Networks Limited", "Unison Networks"),
        ("Vector", "Vector Limited", "Vector Lines"),
        ("Wellington Electricity", "Wellington Electricity Lines Limited", "Wellington Electricity")]
YEARS = [2026, 2027, 2028, 2029, 2030]
NUM = re.compile(r"N/A|-?\d[\d,]*\.?\d*%?")


def clean(t):
    t = re.sub(r"Electricity Distribution Services Default Price-Quality Path Determination 2025 \(#\d+v\d+\)\s*\n\s*\d+", " ", t)
    t = re.sub(r"(Assessment period ending|ending 31 March|period ending|31 March)\s*\d{4}", " ", t)
    t = re.sub(r"\b20(2[5-9]|30)\b", " ", t)  # stray year headers
    t = re.sub(r"\(All amounts in \$000\)|\(\$000\)", " ", t)
    return " ".join(t.split())


def section(text, start, end):
    i = text.index(start); j = text.index(end, i + len(start)); return text[i:j]


def by_edb(sec, n, fill_na=False):
    s = clean(sec)
    keys = [(s.find(k + " ") if s.find(k + " ") >= 0 else s.find(k), k) for k, _, _ in EDBS]
    pos = sorted((p, k) for p, k in keys if p >= 0)
    out = {}
    for idx, (p, k) in enumerate(pos):
        seg = s[p + len(k): pos[idx + 1][0] if idx + 1 < len(pos) else len(s)]
        seg = re.sub(r"Limited|Zealand|Joint|Venture|Distribution|Company|Networks?|Lines|Energy|Network|Electricity", " ", seg)
        vals = NUM.findall(seg)[:n]
        if len(vals) != n: raise SystemExit(f"{k}: expected {n} values, got {vals} in '{seg[:120]}'")
        out[k] = [None if v == "N/A" else float(v.replace(",", "").rstrip("%")) for v in vals]
    missing = [k for k, _, _ in EDBS if k not in out]
    if missing: raise SystemExit(f"missing EDBs: {missing}")
    return out


def write(name, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\r\n"); w.writeheader(); w.writerows(rows)
    print(name, len(rows), "rows")


def main(path):
    t = Path(path).read_text()
    body = t[t.index("Schedule 1.1: Starting prices"):]
    start = by_edb(section(body, "Table 1.1.1: Starting prices", "Schedule 1.1A"), 1)
    xf = by_edb(section(body, "Table 1.2.1: Annual rate of change", "Schedule 1.3"), 1)
    opex = by_edb(section(body, "Table 2.2.1: Forecast opex", "Table 2.2.1A"), 5)
    vca = by_edb(section(body, "Table 2.2.2: Forecast aggregate", "Table 2.2.2A"), 5)
    pl = by_edb(section(body, "Table 3.1.1: Planned accumulated", "Calculation of the planned SAIDI"), 2)
    up = by_edb(section(body, "Table 3.2.1: Unplanned SAIDI limits", "Calculation of the unplanned SAIDI"), 4)
    t41 = by_edb(section(body, "Table 4.1: SAIDI unplanned interruption collars", "The SAIDI planned interruption target"), 3)
    t42 = by_edb(section(body, "Table 4.2: SAIDI planned interruption collars", "The incentive rate for each"), 3)
    ir = by_edb(section(body, "Table 4.3: Incentive rates", "The quality incentive adjustment for a"), 1)
    # Reopener increments (small tables, read by hand from the same document and checked below)
    reop = [("Wellington Electricity Lines Limited", 1, 2027, 314), ("Horizon Energy Distribution Limited", 1, 2028, 1577),
            ("Wellington Electricity Lines Limited", 2, 2028, 1506)]
    s11a = clean(section(body, "Table 1.1A.1", "Schedule 1.2"))
    for _, _, _, v in reop: assert f"{v:,}" in s11a, v
    fcpi = dict(zip(YEARS, [1.0227, 1.0432, 1.0641, 1.0853, 1.1071]))
    assert "1.0227 1.0432 1.0641 1.0853 1.1071" in clean(section(body, "Table 2.2.3:", "Table 2.2.3A"))

    write("dpp4_edbs.csv", [dict(edb_id_name=i, dpp4_name=n, regulation="non-exempt (DPP4)",
                                 dpp4_from=2027 if k == "Aurora Energy" else 2026,
                                 note="On a CPP until 31 March 2026; DPP4 from RY27" if k == "Aurora Energy" else
                                      ("Includes Nelson Electricity after the merger" if k == "Network Tasman" else ""))
                            for k, n, i in EDBS])
    write("dpp4_revenue.csv", [dict(edb_id_name=i, dpp4_name=n, fnar_first_year_000=start[k][0],
                                    first_assessment_period=2027 if k == "Aurora Energy" else 2026,
                                    x_factor_pct=xf[k][0],
                                    reopener_increments="; ".join(f"event {e}: {v:,} from RY{y % 100}" for nm, e, y, v in reop if nm == n),
                                    source=SRC, page="47-49", url=URL) for k, n, i in EDBS])
    write("dpp4_quality.csv", [dict(edb_id_name=i, dpp4_name=n,
                                    unplanned_saidi_limit=up[k][0], unplanned_saifi_limit=up[k][1],
                                    saidi_boundary=up[k][2], saifi_boundary=up[k][3],
                                    unplanned_saidi_collar=t41[k][0], unplanned_saidi_target=t41[k][1], unplanned_saidi_cap=t41[k][2],
                                    planned_saidi_accum_limit_5yr=pl[k][0], planned_saifi_accum_limit_5yr=pl[k][1],
                                    planned_saidi_collar=t42[k][0], planned_saidi_target=t42[k][1], planned_saidi_cap=t42[k][2],
                                    incentive_rate_per_min=ir[k][0], extreme_event_saidi_24h=120, extreme_event_cmi_24h=6000000,
                                    source=SRC, page="66-77", url=URL) for k, n, i in EDBS])
    rows = []
    for k, n, i in EDBS:
        for yi, y in enumerate(YEARS):
            rows.append(dict(edb_id_name=i, dpp4_name=n, ry=y, forecast_opex_nominal_000=opex[k][yi],
                             forecast_vca_nominal_000=vca[k][yi], forecast_cpi_index=fcpi[y],
                             note="VCA excludes reopener increments (Table 2.2.2A)" if k in ("Horizon Energy", "Wellington Electricity") else "",
                             source=SRC, page="61-65", url=URL))
    write("dpp4_allowances.csv", rows)


if __name__ == "__main__":
    main(sys.argv[1])
