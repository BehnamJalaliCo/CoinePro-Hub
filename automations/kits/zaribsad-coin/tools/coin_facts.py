"""The coin's facts at the moment of making (CoinGecko + LBank public APIs, no key; LBank V3, V2 fallback):
price, 24h/7d/30d/1y change, rank, ATH, supply, genesis, and the REAL daily price series of the past
year (`series_1y`: [[YYYY-MM-DD, usd], …], for THE DESK's charts: DESK.lineChart). Usage:
  python3 -I tools/coin_facts.py <coingecko id> <lbank symbol> out.json
Every number in the reel comes from this file; say «در لحظه‌ی ساخت این ویدیو»."""

import json
import sys
import time
import urllib.request
from datetime import UTC, datetime


def get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "zaribsad-kit/1"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def lbank_v3_ticker(symbol: str) -> dict:
    """LBank API V3 spot ticker (V2 retires 2027-01-01). `symbols` MUST be an array: the string
    form answers code 400. `price24hPcnt` is a FRACTION (0.0205 = +2.05 %), V2's `change` was a
    percent, so it is turned into a percent here."""
    body = json.dumps({"category": "spot", "symbols": [symbol.lower()]}).encode()
    req = urllib.request.Request(
        "https://openapi.lbank.com/api/v3/market/tickers", data=body, method="POST",
        headers={"User-Agent": "zaribsad-kit/1", "Content-Type": "application/json",
                 "ex-timestamp": str(time.time_ns())})
    with urllib.request.urlopen(req, timeout=20) as r:
        d = json.load(r)
    if d.get("code") != 200:
        raise RuntimeError(f"LBank V3 code {d.get('code')}: {d.get('message')}")
    row = next(x for x in d["data"]["list"] if x.get("symbol") == symbol.lower())
    return {"last": float(row["lastPrice"]), "change_24h_pct": round(float(row["price24hPcnt"]) * 100, 4),
            "api": "v3"}


def lbank_v2_ticker(symbol: str) -> dict:
    t = get(f"https://api.lbkex.com/v2/ticker/24hr.do?symbol={symbol}")["data"][0]["ticker"]
    return {"last": float(t["latest"]), "change_24h_pct": float(t["change"]), "api": "v2"}


def main() -> None:
    cg_id, lb_sym, out = sys.argv[1], sys.argv[2], sys.argv[3]
    d = get(f"https://api.coingecko.com/api/v3/coins/{cg_id}?localization=false&tickers=false"
            "&community_data=false&developer_data=false")
    m = d["market_data"]
    facts = {
        "at_utc": datetime.now(UTC).isoformat(timespec="minutes"),
        "name": d.get("name"), "symbol": str(d.get("symbol", "")).upper(),
        "rank": d.get("market_cap_rank"), "genesis": d.get("genesis_date"),
        "price_usd": m["current_price"]["usd"],
        "change_pct": {k: m.get(f"price_change_percentage_{k}") for k in ("24h", "7d", "30d", "1y")},
        "ath_usd": m["ath"]["usd"], "ath_date": str(m["ath_date"]["usd"])[:10],
        "circulating": m.get("circulating_supply"), "max_supply": m.get("max_supply"),
        "market_cap_usd": m["market_cap"]["usd"],
        "categories": d.get("categories"),
        "homepage": (d.get("links") or {}).get("homepage", [None])[0],
        # the coin's OFFICIAL logo (never let an AI draw a logo): download it with curl
        "logo": (d.get("image") or {}).get("large"),
    }
    try:  # the real series for the charts on screen (one point a day, the last year)
        ch = get(f"https://api.coingecko.com/api/v3/coins/{cg_id}/market_chart?vs_currency=usd&days=365&interval=daily")
        facts["series_1y"] = [[datetime.fromtimestamp(ms / 1000, UTC).strftime("%Y-%m-%d"), round(v, 8)]
                              for ms, v in ch.get("prices", [])]
    except Exception as e:  # noqa: BLE001
        facts["series_1y"] = []
        facts["series_error"] = str(e)[:200]
    try:  # V3 first, V2 while it still answers
        facts["lbank"] = lbank_v3_ticker(lb_sym)
    except Exception as e3:  # noqa: BLE001
        try:
            facts["lbank"] = lbank_v2_ticker(lb_sym)
            facts["lbank"]["v3_error"] = str(e3)[:200]
        except Exception as e:  # noqa: BLE001
            facts["lbank"] = {"error": str(e)[:200], "v3_error": str(e3)[:200]}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(facts, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: facts[k] for k in ("symbol", "price_usd", "change_pct", "rank")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
