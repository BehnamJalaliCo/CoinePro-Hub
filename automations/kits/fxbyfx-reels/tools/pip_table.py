#!/usr/bin/env python3
"""The fxbyfx DM gift (the growth scout's 12-09 05:30Z brief #5): a table the viewer can use right away —
the pip value in US dollars of the 8 major pairs at 1 / 0.1 / 0.01 lot — plus the lot-size formula.

The rates are the European Central Bank's euro reference rates of the latest business day (official, free, no
key): https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml. Pip values of pairs whose quote currency
is not USD move with the rate; the table says the ECB date.

Usage (run with python3 -I, from the day's folder):
  python3 -I KIT/tools/pip_table.py                 print the comment.txt `reply:` lines (the table + the formula)
  python3 -I KIT/tools/pip_table.py --json          the numbers as JSON (for qc/facts.md)
  python3 -I KIT/tools/pip_table.py --xml FILE      read a saved copy of the ECB file instead of fetching it

Maths (a USD account; 1 lot = 100,000 units of the base currency; a pip = 0.0001, 0.01 for a JPY quote):
  EURUSD GBPUSD AUDUSD NZDUSD   10 USD per lot (the quote is USD)
  USDJPY                        1000 JPY per lot  -> 1000 / USDJPY
  USDCHF USDCAD                 10 CHF / CAD      -> 10 / USDCHF, 10 / USDCAD
  EURGBP                        10 GBP per lot    -> 10 x GBPUSD
"""

from __future__ import annotations

import json
import re
import sys
import urllib.request

ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
PAIRS = ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDJPY", "USDCHF", "USDCAD", "EURGBP"]
LOTS = [1.0, 0.1, 0.01]


def ecb_rates(xml: str) -> tuple[str, dict[str, float]]:
    day = re.search(r"time=['\"](\d{4}-\d{2}-\d{2})['\"]", xml)
    rates = {c: float(r) for c, r in re.findall(r"currency=['\"]([A-Z]{3})['\"]\s+rate=['\"]([0-9.]+)['\"]", xml)}
    need = {"USD", "JPY", "GBP", "CHF", "CAD", "AUD", "NZD"}
    if not day or not need <= rates.keys():
        raise SystemExit(f"ECB file incomplete: missing {sorted(need - rates.keys())}")
    return day.group(1), rates


def pip_per_lot(eur: dict[str, float]) -> tuple[dict[str, float], dict[str, float]]:
    """USD pip value of 1 lot per pair, and the cross rates used (from EUR-based reference rates)."""
    usd = eur["USD"]
    fx = {
        "USDJPY": eur["JPY"] / usd, "USDCHF": eur["CHF"] / usd, "USDCAD": eur["CAD"] / usd,
        "GBPUSD": usd / eur["GBP"], "EURUSD": usd, "AUDUSD": usd / eur["AUD"], "NZDUSD": usd / eur["NZD"],
        "EURGBP": eur["GBP"],
    }
    pip = {p: 10.0 for p in ("EURUSD", "GBPUSD", "AUDUSD", "NZDUSD")}
    pip["USDJPY"] = 1000.0 / fx["USDJPY"]
    pip["USDCHF"] = 10.0 / fx["USDCHF"]
    pip["USDCAD"] = 10.0 / fx["USDCAD"]
    pip["EURGBP"] = 10.0 * fx["GBPUSD"]
    return pip, fx


def money(x: float) -> str:
    return f"${x:.2f}" if x < 100 else f"${x:.0f}"


def reply_lines(day: str, pip: dict[str, float]) -> list[str]:
    # Every table row and the worked sum are plain Latin (pair, $ values, digits) so they read left to right in
    # one order on any phone; the Persian lines carry only a date or a Persian digit, nothing a bidi run reorders.
    rows = [f"{p}: 1 lot {money(pip[p])} | 0.1 lot {money(pip[p] * 0.1)} | 0.01 lot {money(pip[p] * 0.01)}"
            for p in PAIRS]
    return [
        f"📊 ارزش هر پیپ به دلار، برای حساب دلاری (نرخ‌های بانک مرکزی اروپا، {day}):",
        *rows,
        "📐 فرمول حجم: لات = ریسک دلاری ÷ (حد ضرر به پیپ × ارزش یک پیپِ ۱ لات)",
        "مثال: ریسک ۲۰ دلار، حد ضرر ۲۰ پیپ، یورو/دلار:",
        "20 ÷ (20 × 10) = 0.1 lot",
    ]


def main() -> int:
    args = sys.argv[1:]
    if "--xml" in args:
        with open(args[args.index("--xml") + 1], encoding="utf-8") as f:
            xml = f.read()
    else:
        req = urllib.request.Request(ECB, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=30) as r:
            xml = r.read().decode("utf-8", "replace")
    day, eur = ecb_rates(xml)
    pip, fx = pip_per_lot(eur)
    if "--json" in args:
        print(json.dumps({"source": ECB, "ecb_date": day, "rates": {k: round(v, 5) for k, v in fx.items()},
                          "pip_usd": {p: {str(lot): round(pip[p] * lot, 4) for lot in LOTS} for p in PAIRS}},
                         ensure_ascii=False, indent=1))
        return 0
    for ln in reply_lines(day, pip):
        print(f"reply: {ln}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
