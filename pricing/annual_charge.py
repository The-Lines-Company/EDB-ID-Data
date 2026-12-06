#!/usr/bin/env python3
"""Annual residential lines charge for every pricing region, from the repo tables.

    python pricing/annual_charge.py                 # 8,000 kWh, writes the CSV below
    python pricing/annual_charge.py --kwh 6000      # any annual consumption
    python pricing/annual_charge.py --out -         # print instead of writing a file

Inputs (all in pricing/):
  tariffs_RY27_residential.csv        fixed charge, band rates, discounts per tariff
  tariffs_RY27_residential_bands.csv  when each band applies (first matching rule wins)
  loadshape_residential.csv           share of annual kWh in each month x weekday/weekend x half-hour

Method: annual kWh is spread over the 1,152 load-shape buckets; each bucket is priced at
the band whose rule matches its month, day type and start time (else the default band).
kWh are grossed up by the tariff's loss factor where the schedule prices at the GXP, and
Vector's estimated transmission adder is included. Fixed charge x 365 days. All $ excl GST.
Gross figures exclude discounts; posted discounts are shown separately and netted off in
total_net. Public holidays are treated as normal days.
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def num(v: str, default: float = 0.0) -> float:
    return float(v) if v not in ("", None) else default


def pairs(v: str) -> dict[str, float]:
    return {k: float(x) for k, x in (p.split("=") for p in v.split(";") if p)} if v else {}


def load():
    tariffs = list(csv.DictReader(open(HERE / "tariffs_RY27_residential.csv", encoding="utf-8")))
    rules = defaultdict(list)
    for r in csv.DictReader(open(HERE / "tariffs_RY27_residential_bands.csv", encoding="utf-8")):
        rules[r["tariff_id"]].append(r)
    for v in rules.values():
        v.sort(key=lambda r: int(r["rule_order"]))
    shape = [(int(r["month"]), r["daytype"], int(r["hh"]), float(r["share"]))
             for r in csv.DictReader(open(HERE / "loadshape_residential.csv"))]
    return tariffs, rules, shape


def band_for(rs, month: int, daytype: str, hour: float) -> str:
    for r in rs:
        if r["days"] == "all other times":
            return r["band"]
        if r["months"] != "all" and str(month) not in r["months"].split(","):
            continue
        if r["days"] == "weekdays" and daytype != "wd":
            continue
        if r["days"] == "weekends" and daytype != "we":
            continue
        if float(r["from_hour"]) <= hour < float(r["to_hour"]):
            return r["band"]
    raise ValueError("no default band")


def price(t, rs, shape, kwh: float) -> dict:
    rates = pairs(t["bands"])
    loss = num(t["loss_factor_applied"], 1.0)
    band_kwh = defaultdict(float)
    for month, daytype, hh, share in shape:
        band_kwh[band_for(rs, month, daytype, hh / 2)] += kwh * share
    variable = sum(k * loss * rates[b] for b, k in band_kwh.items())
    transmission = kwh * loss * num(t["transmission_adder_estimate"])
    fixed = num(t["fixed_per_day"]) * 365
    gross = fixed + variable + transmission

    disc = num(t["discount_fixed_per_day"]) * 365
    cap = num(t["discount_per_kwh_cap_kwh"], 0) or kwh
    disc += num(t["discount_per_kwh"]) * min(kwh, cap)
    disc += num(t["discount_pct"]) * gross
    disc += num(t["discount_annual"])
    disc += sum(k * pairs(t["discount_per_band"]).get(b, 0) for b, k in band_kwh.items())

    peakish = sum(k for b, k in band_kwh.items() if b.startswith("peak"))
    return dict(
        tariff_id=t["tariff_id"], edb_id_name=t["edb_id_name"], code=t["code"], region=t["region"],
        price_code=t["price_code"], annual_kwh=round(kwh), fixed_annual=round(fixed, 2),
        variable_annual=round(variable, 2), transmission_estimate=round(transmission, 2),
        total_gross=round(gross, 2), cents_per_kwh_gross=round(100 * gross / kwh, 2),
        fixed_share=round(fixed / gross, 3), peak_kwh_share=round(peakish / kwh, 3),
        discount_posted=t["discount_posted"], discount_annual=round(disc, 2),
        total_net=round(gross - disc, 2), notes=t["notes"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--kwh", type=float, default=8000)
    ap.add_argument("--out", default=None, help="output CSV path, or - for stdout")
    a = ap.parse_args()
    tariffs, rules, shape = load()
    rows = sorted((price(t, rules[t["tariff_id"]], shape, a.kwh) for t in tariffs),
                  key=lambda r: r["total_gross"])
    for i, r in enumerate(rows, 1):
        r["rank_gross"] = i
    out = a.out or str(HERE / f"annual_charge_{int(a.kwh)}kWh_RY27.csv")
    f = sys.stdout if out == "-" else open(out, "w", newline="", encoding="utf-8")
    w = csv.DictWriter(f, fieldnames=["rank_gross", *[k for k in rows[0] if k != "rank_gross"]])
    w.writeheader()
    w.writerows(rows)
    if out != "-":
        print(f"{len(rows)} tariffs -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
