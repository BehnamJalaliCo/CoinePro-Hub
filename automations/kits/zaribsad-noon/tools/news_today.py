"""Today's market and news, fetched at the moment of making (public sources, no key):
CoinGecko global + BTC/ETH, the fear & greed index, Cointelegraph's feed, TradeYar's own Persian
news channel (@TradeYarNews, public preview). Usage: python3 -I tools/news_today.py out.json
Every number in the reel comes from this file («در لحظه‌ی ساخت این ویدیو»). `shock`: BTC's 24 h
move, `big_move` at ±5 % (2026-12-07). The fear & greed index stays in the file as context only: never a reel's topic.
`crash` (⟨2026-12-07⟩, growth scout's 4th pack): BTC's hourly candles of the last 48 h from Binance's public
market data, CoinGecko's hourly prices as the second source; `crash_day` when BTC fell 8 % or more (the 36 h
peak to the low after it, or yesterday's UTC close to close), with the peak, the bottom and, per leverage, when
an isolated long opened at the peak was liquidated and how many hours that came before the bottom."""

import html
import json
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import UTC, datetime, timedelta

UA = {"User-Agent": "zaribsad-kit/1"}


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return r.read()


def safe(fn):  # one source down never stops the others
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:200]}


def market() -> dict:
    g = json.loads(get("https://api.coingecko.com/api/v3/global"))["data"]
    p = json.loads(get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum"
                       "&vs_currencies=usd&include_24hr_change=true"))
    return {"total_mcap_usd": g["total_market_cap"]["usd"],
            "mcap_change_24h_pct": g["market_cap_change_percentage_24h_usd"],
            "btc_dominance_pct": g["market_cap_percentage"]["btc"],
            "btc": p["bitcoin"], "eth": p["ethereum"]}


def btc_move(m: dict) -> dict:
    """⟨2026-12-07⟩ The day's shock number (growth scout's third pack): BTC's 24 h move; ±5 % or more
    = `big_move`, and that move is the reel's hook."""
    if not isinstance(m, dict) or "btc" not in m:
        return {"error": "no market data"}
    pct = float(m["btc"].get("usd_24h_change") or 0.0)
    return {"btc_usd": m["btc"].get("usd"), "btc_24h_pct": round(pct, 2), "big_move": abs(pct) >= 5.0,
            "direction": "up" if pct > 0 else "down" if pct < 0 else "flat",
            "eth_24h_pct": round(float(m.get("eth", {}).get("usd_24h_change") or 0.0), 2),
            "mcap_24h_pct": round(float(m.get("mcap_change_24h_pct") or 0.0), 2),
            "btc_dominance_pct": round(float(m.get("btc_dominance_pct") or 0.0), 2)}


KLINES = "https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval={i}&limit={n}"
CG_HOURLY = "https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days=2"
CRASH_PCT = 8.0
MMR = 0.005  # a typical first-tier maintenance margin; the reel says the exchange's own figure, checked today
TEHRAN = timedelta(hours=3, minutes=30)


def _stamp(ms: int) -> dict:
    t = datetime.fromtimestamp(ms / 1000, UTC)
    return {"utc": t.strftime("%Y-%m-%d %H:%M"), "tehran": (t + TEHRAN).strftime("%Y-%m-%d %H:%M")}


def crash() -> dict:
    """⟨2026-12-07⟩ The crash-day test and its numbers, every one with its source and time."""
    h = [[int(k[0]), float(k[2]), float(k[3]), float(k[4])]
         for k in json.loads(get(KLINES.format(i="1h", n=48)))]  # open ms, high, low, close
    d = [[int(k[0]), float(k[1]), float(k[4])] for k in json.loads(get(KLINES.format(i="1d", n=3)))]
    now_ms = h[-1][0] + 3_600_000
    win = [k for k in h if k[0] >= now_ms - 36 * 3_600_000]
    pk = max(range(len(win)), key=lambda i: win[i][1])
    after = win[pk:]
    lo = min(range(len(after)), key=lambda i: after[i][2])
    peak, low = win[pk], after[lo]
    drop = (low[2] / peak[1] - 1) * 100
    y = d[-2] if len(d) >= 2 else None  # yesterday's UTC day (the last row is today's, still open)
    prev_close = d[-3][2] if len(d) >= 3 else None
    y_pct = (y[2] / prev_close - 1) * 100 if y and prev_close else None
    levs = []
    for lev in (5, 10, 20, 25, 50, 100):
        liq = peak[1] * (1 - 1 / lev + MMR)
        hit = next((k for k in win[pk:] if k[2] <= liq), None)
        levs.append({"leverage": lev, "liq_price": round(liq, 1),
                     "liquidated_hour": _stamp(hit[0]) if hit else None,
                     "hours_before_bottom": round((low[0] - hit[0]) / 3_600_000, 1) if hit else None})
    cg = {}
    try:  # the second source: CoinGecko's hourly prices over the same stretch
        pts = [p for p in json.loads(get(CG_HOURLY))["prices"] if peak[0] - 3_600_000 <= p[0] <= now_ms]
        if pts:
            hi_p, lo_p = max(pts, key=lambda p: p[1]), min(pts, key=lambda p: p[1])
            cg = {"high_usd": round(hi_p[1], 1), "high_at": _stamp(int(hi_p[0])), "low_usd": round(lo_p[1], 1),
                  "low_at": _stamp(int(lo_p[0])), "drop_pct": round((lo_p[1] / hi_p[1] - 1) * 100, 2),
                  "source": CG_HOURLY}
    except Exception as e:  # noqa: BLE001
        cg = {"error": str(e)[:200]}
    return {"crash_day": drop <= -CRASH_PCT or (y_pct is not None and y_pct <= -CRASH_PCT),
            "threshold_pct": -CRASH_PCT,
            "drop_36h": {"peak_usd": peak[1], "peak_hour": _stamp(peak[0]), "bottom_usd": low[2],
                         "bottom_hour": _stamp(low[0]), "drop_pct": round(drop, 2), "last_close_usd": h[-1][3],
                         "rebound_from_bottom_pct": round((h[-1][3] / low[2] - 1) * 100, 2)},
            "yesterday_utc": {"day": _stamp(y[0])["utc"][:10], "open_usd": y[1], "close_usd": y[2],
                              "close_to_close_pct": round(y_pct, 2) if y_pct is not None else None} if y else None,
            "isolated_long_from_peak": {"mmr_assumed": MMR, "rows": levs,
                                        "note": "liq ≈ peak × (1 − 1/leverage + mmr), last price, no fees"},
            "source": {"binance_1h": KLINES.format(i="1h", n=48), "binance_1d": KLINES.format(i="1d", n=3),
                       "fetched_utc": datetime.now(UTC).strftime("%Y-%m-%d %H:%M")},
            "coingecko_check": cg}


def fear_greed() -> dict:
    d = json.loads(get("https://api.alternative.me/fng/?limit=2"))["data"]
    return {"today": d[0]["value"], "label": d[0]["value_classification"],
            "yesterday": d[1]["value"] if len(d) > 1 else None}


def cointelegraph() -> list:
    root = ET.fromstring(get("https://cointelegraph.com/rss"))
    out = []
    for it in root.iter("item"):
        out.append({"title": (it.findtext("title") or "").strip(), "at": it.findtext("pubDate"),
                    "link": it.findtext("link")})
        if len(out) >= 12:
            break
    return out


def tradeyar_news() -> list:
    page = get("https://t.me/s/TradeYarNews").decode("utf-8", "replace")
    posts = re.findall(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', page, re.S)
    clean = [html.unescape(re.sub(r"<[^>]+>", " ", p)).strip() for p in posts]
    return [re.sub(r"\s+", " ", c)[:600] for c in clean[-12:]]


def main() -> None:
    out = {"at_utc": datetime.now(UTC).isoformat(timespec="minutes"), "market": safe(market),
           "fear_greed": safe(fear_greed), "cointelegraph": safe(cointelegraph),
           "tradeyar_news": safe(tradeyar_news)}
    out["shock"] = btc_move(out["market"])
    out["shock"]["crash"] = safe(crash)
    with open(sys.argv[1], "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    m = out["market"]
    c = out["shock"]["crash"]
    print(json.dumps({"btc": m.get("btc"), "shock": {k: v for k, v in out["shock"].items() if k != "crash"},
                      "crash_day": c.get("crash_day"), "drop_36h_pct": (c.get("drop_36h") or {}).get("drop_pct"),
                      "headlines": len(out["cointelegraph"]) if isinstance(out["cointelegraph"], list) else 0,
                      "ty_posts": len(out["tradeyar_news"]) if isinstance(out["tradeyar_news"], list) else 0},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
