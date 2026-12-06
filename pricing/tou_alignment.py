#!/usr/bin/env python3
"""Time-of-use band alignment across EDBs, from the RY27 residential tariff tables.

    python pricing/tou_alignment.py

Writes (in pricing/):
  tou_halfhour_matrix_RY27.csv  band class for every tariff x season x day type x half-hour
                                (winter = July, summer = January), so windows can be compared
  tou_band_summary_RY27.csv     one row per tariff: peak / shoulder / low windows in words,
                                which days and months peak applies, structure type and pattern
                                group, overlap with the common peak core, and the bands check

Band classes: peak, shoulder, low (off-peak / night / weekend), day (day rate of a
day/night tariff), flat (anytime or seasonal-only). Pattern groups compare the
winter weekday peak window, so tariffs with identical peak hours fall in one group.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORE = set(range(14, 19)) | set(range(35, 40))   # 07:00-09:30 and 17:30-20:00: inside every peak

CLASS = {"peak": "peak", "peak_winter": "peak", "peak_summer": "peak", "shoulder": "shoulder",
         "off": "low", "night": "low", "super_off": "low", "weekend": "low", "nightwe": "low",
         "day": "day", "anytime": "flat", "winter": "flat", "summer": "flat"}


def load():
    tariffs = list(csv.DictReader(open(HERE / "tariffs_RY27_residential.csv", encoding="utf-8")))
    rules = defaultdict(list)
    for r in csv.DictReader(open(HERE / "tariffs_RY27_residential_bands.csv", encoding="utf-8")):
        rules[r["tariff_id"]].append(r)
    for v in rules.values():
        v.sort(key=lambda r: int(r["rule_order"]))
    return tariffs, rules


def band(rs, month, daytype, hh):
    hour = hh / 2
    for r in rs:
        if r["days"] == "all other times":
            return r["band"]
        if r["months"] != "all" and str(month) not in r["months"].split(","):
            continue
        if (r["days"] == "weekdays" and daytype != "wd") or (r["days"] == "weekends" and daytype != "we"):
            continue
        if float(r["from_hour"]) <= hour < float(r["to_hour"]):
            return r["band"]


def windows(slots: list[int]) -> str:
    """Half-hour indexes -> '07:00-09:30, 17:30-20:00' (wrapping past midnight)."""
    if not slots:
        return ""
    s = sorted(set(slots))
    runs, start, prev = [], s[0], s[0]
    for x in s[1:]:
        if x != prev + 1:
            runs.append((start, prev + 1)); start = x
        prev = x
    runs.append((start, prev + 1))
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][1] == 48:
        runs = [(runs[-1][0], runs[0][1] + 48)] + runs[1:-1]
    f = lambda h: f"{(h % 48) // 2:02d}:{30 * (h % 2):02d}"
    return ", ".join(f"{f(a)}-{f(b)}" for a, b in runs)


def main():
    tariffs, rules = load()
    matrix, summary = [], []
    for t in tariffs:
        rs = rules[t["tariff_id"]]
        grid = {}
        for season, month in (("winter", 7), ("summer", 1)):
            for dt in ("wd", "we"):
                for hh in range(48):
                    b = band(rs, month, dt, hh)
                    c = CLASS[b]
                    grid[season, dt, hh] = c
                    matrix.append(dict(tariff_id=t["tariff_id"], edb_id_name=t["edb_id_name"], code=t["code"],
                                       region=t["region"], season=season, daytype=dt, hh=hh,
                                       start_time=f"{hh // 2:02d}:{30 * (hh % 2):02d}", band=b, band_class=c))
        classes = set(grid.values())
        if classes <= {"flat"}:
            structure = "flat"
        elif "peak" in classes:
            structure = "peak/shoulder/off-peak" if "shoulder" in classes else "peak/off-peak"
        else:
            structure = "day/night"
        sel = lambda s, d, c: [h for h in range(48) if grid[s, d, h] == c]
        top = "peak" if "peak" in classes else ("day" if "day" in classes else None)
        wpk = sel("winter", "wd", top) if top else []
        peak_days = ("weekdays and weekends" if top and sel("winter", "we", top) else "weekdays") if top else ""
        summer = ""
        if top == "peak":
            summer = "same as winter" if sel("summer", "wd", "peak") == wpk else (
                "no peak in summer" if not sel("summer", "wd", "peak") else windows(sel("summer", "wd", "peak")))
        we_shoulder = windows(sel("winter", "we", "shoulder"))
        summary.append(dict(
            tariff_id=t["tariff_id"], edb_id_name=t["edb_id_name"], code=t["code"], region=t["region"],
            structure=structure, peak_window_winter_weekday=windows(wpk) if top == "peak" else "",
            day_window=windows(wpk) if top == "day" else "",
            shoulder_window_weekday=windows(sel("winter", "wd", "shoulder")),
            weekend_treatment=("peak as weekdays" if peak_days == "weekdays and weekends" and top == "peak"
                               else f"shoulder {we_shoulder}" if we_shoulder
                               else "day/night as weekdays" if top == "day" and peak_days != "weekdays"
                               else "all low" if top else "flat"),
            peak_days=peak_days, summer_peak=summer,
            peak_hours_per_weekday=len(wpk) / 2 if top == "peak" else "",
            core_overlap=f"{len(CORE & set(wpk)) / len(CORE):.0%}" if top == "peak" else "",
            pattern_group="", bands_check=t["bands_check"]))
    groups = defaultdict(list)
    for s in summary:
        key = s["peak_window_winter_weekday"] or (f"day {s['day_window']}" if s["day_window"] else "flat")
        groups[key].append(s)
    order = sorted(groups, key=lambda k: (-len(groups[k]), k))
    for i, k in enumerate(order):
        for s in groups[k]:
            s["pattern_group"] = f"{chr(65 + i)}: {k}"
    summary.sort(key=lambda s: (s["pattern_group"], s["edb_id_name"], s["region"]))
    for name, rows in (("tou_halfhour_matrix_RY27.csv", matrix), ("tou_band_summary_RY27.csv", summary)):
        with open(HERE / name, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader(); w.writerows(rows)
    for k in order:
        print(f"{len(groups[k]):>2}  {k:<38} {', '.join(sorted({s['code'] for s in groups[k]}))}")


if __name__ == "__main__":
    main()
