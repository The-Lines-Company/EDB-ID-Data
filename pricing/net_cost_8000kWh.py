"""Net lines cost for an 8,000 kWh home: standard residential tariff less discounts and trust payments.

All $ excl GST, matching the tariff tables. A trust's cash payment offsets a GST-inclusive bill, so it is
divided by 1.15 to sit on the same footing (a $377 payment is worth $327.83 off an excl-GST charge).

Sources of the reduction, in order of preference:
  posted     - discount in the pricing schedule, modelled in annual_charge_8000kWh_RY27.csv
  stated     - per-ICP or capped amount announced by the EDB for 2026 (not in the schedule)
  estimated  - FY26 annual report discount as a share of lines revenue, applied to this bill
  trust      - cash distribution announced by the owning trust (latest year found)
"""
import csv
from pathlib import Path

HERE = Path(__file__).parent
GST = 1.15
ar = {r["edb_id_name"]: r for r in csv.DictReader(open(HERE.parent / "annual_reports/ar_metrics_wide.csv")) if r["fy"] == "2026"}

def ar_pct(edb):
    return float(ar[edb]["discount_pct_of_lines_rev"]) / 100

# Extra reductions keyed by tariff_id: list of (kind, amount_or_None, note, source_url).
# None amount = use the annual report share of the gross bill.
EXTRA = {
    "ardhsu": [], "ARHSU": [],
    "eanetworks": [("estimated", None, "Consumer rebate paid outside the schedule; FY26 annual report rebate was {pct:.1f}% of lines revenue", "")],
    "wel": [("estimated", None, "Discount is the same percentage of lines charges for all mass-market customers; FY26 annual report discount was {pct:.1f}% of lines revenue", "https://wel.co.nz/about-us/regulatory-disclosures/wel-electricity-discount-programme/")],
    "westpower": [("estimated", None, "Special discount of $5.5m for 2026/27 not posted per consumer; FY26 annual report discount was {pct:.1f}% of lines revenue", "")],
    "nwl": [("estimated", None, "Discount not in the schedule; FY26 annual report discount was {pct:.1f}% of lines revenue", "")],
    "northpower": [("stated", 277.10, "2026 Northpower Pricing Discount; most customers receive near the $277.10 + GST cap", "https://northpower.nz/?p=172549")],
    "marlborough": [("trust", 50 / GST, "Marlborough Electric Power Trust 2026 distribution, $50 tax-paid per consumer", "https://www.marlboroughlines.co.nz/news/mept-distribution-payment-2026")],
    "unison_hb": [("trust", 270 / GST, "Hawke's Bay Power Consumers' Trust dividend, $270 (2025; the 2026 amount was not found). Napier and Hastings consumers only", "https://www.nzherald.co.nz/hawkes-bay-today/news/power-consumers-must-register-to-get-270-payment-in-hawkes-bay/NLQ6QATNQ5AQHOWSTV4JXAUUBI/")],
    "vector_auckland": [("trust", 377 / GST, "Entrust dividend 2026, $377 per ICP (central, east and south Auckland only)", "https://entrustnz.co.nz/entrust-dividend/faqs/dividend-information/")],
}

# Notes where nothing is added
NOTE_ONLY = {
    "Alpine Energy": "LineTrust South Canterbury's dividend was withdrawn after the overcharging; Alpine paid no dividend in FY25 or FY26",
    "Centralines": "Central Hawke's Bay Consumers' Power Trust has paid dividends in past years; no FY26 network discount and no 2026 trust amount found",
    "Buller Electricity": "Buller Electricity paid no dividend to its trust in FY26; no consumer payment found",
    "Powerco": "TECT's rebate (Tauranga) is tied to Mercury/Trustpower customers rather than the network, so it is left out",
    "Top Energy": "Top Energy Consumer Trust may make a separate distribution; not included",
}

def key(r):
    t, e, reg = r["tariff_id"], r["edb_id_name"], r["region"]
    if e == "Vector Lines" and reg == "Auckland": return "vector_auckland"
    if e == "Unison Networks" and reg.startswith("Hawke"): return "unison_hb"
    if e == "Marlborough Lines": return "marlborough"
    if e == "Northpower": return "northpower"
    if e == "WEL Networks": return "wel"
    if e == "Westpower": return "westpower"
    if e == "Network Waitaki": return "nwl"
    if e == "EA Networks": return "eanetworks"
    return t

rows = []
for r in csv.DictReader(open(HERE / "annual_charge_8000kWh_RY27.csv")):
    gross, posted = float(r["total_gross"]), float(r["discount_annual"])
    stated = est = trust = 0.0
    notes, urls = [], []
    if posted:
        notes.append(f"Posted discount ${posted:,.2f}")
    for kind, amt, note, url in EXTRA.get(key(r), []):
        if amt is None:
            p = ar_pct(r["edb_id_name"]); amt = gross * p; note = note.format(pct=p * 100)
        amt = round(amt, 2)
        if kind == "stated": stated += amt
        elif kind == "estimated": est += amt
        else: trust += amt
        notes.append(note); urls.append(url)
    if r["edb_id_name"] in NOTE_ONLY:
        notes.append(NOTE_ONLY[r["edb_id_name"]])
    net = gross - posted - stated - est - trust
    basis = "posted" if posted else ""
    for k, v in (("stated", stated), ("estimated", est), ("trust", trust)):
        if v: basis = (basis + " + " if basis else "") + k
    rows.append(dict(tariff=f'{r["edb_id_name"]} – {r["region"]}', edb_id_name=r["edb_id_name"], region=r["region"], price_code=r["price_code"],
                     gross=round(gross, 2), posted_discount=round(posted, 2), stated_discount=stated,
                     estimated_discount=est, trust_payment_excl_gst=trust, net=round(net, 2),
                     reduction_pct=round((gross - net) / gross * 100, 1), basis=basis or "none",
                     notes="; ".join(notes), source_url=" ".join(u for u in urls if u)))
rows.sort(key=lambda x: x["net"])
for i, x in enumerate(rows, 1): x["rank_net"] = i
out = HERE / "net_cost_8000kWh_RY27.csv"
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, ["rank_net"] + [k for k in rows[0] if k != "rank_net"], lineterminator="\r\n")
    w.writeheader(); w.writerows(rows)
print(len(rows), "tariffs ->", out.name)
