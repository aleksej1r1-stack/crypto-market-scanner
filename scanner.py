#!/usr/bin/env python3
"""Read-only Binance 4H market scanner. Standard library only."""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

# Binance's official public market-data-only endpoint for Spot.
# It avoids depending on the standard Spot API host, which returned HTTP 451
# from the GitHub-hosted runner during the first test.
BASE_SPOT = "https://data-api.binance.vision"
BASE_FUT = "https://fapi.binance.com"
COINS = ["TAO", "FET", "RENDER", "VIRTUAL", "GRT", "ETH", "SOL", "INJ",
         "NEAR", "APT", "SEI", "ACE", "ZEC", "IRYS", "APE"]
INTERVAL = "4h"

def get_json(base, path, params=None):
    query = urllib.parse.urlencode(params or {})
    url = base + path + (("?" + query) if query else "")
    req = urllib.request.Request(url, headers={"User-Agent": "crypto-market-scanner/1.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))

def sma(values, period):
    return sum(values[-period:]) / period if len(values) >= period else None

def rsi(values, period=14):
    if len(values) <= period:
        return None
    changes = [values[i] - values[i-1] for i in range(1, len(values))]
    gains = [max(x, 0.0) for x in changes[-period:]]
    losses = [max(-x, 0.0) for x in changes[-period:]]
    avg_gain, avg_loss = sum(gains)/period, sum(losses)/period
    if avg_loss == 0:
        return 100.0 if avg_gain else 50.0
    return 100 - 100 / (1 + avg_gain / avg_loss)

def fmt(value, digits=4):
    return "н/д" if value is None else f"{value:.{digits}f}"

def pct_change(old, new):
    return None if not old else (new / old - 1) * 100

def fetch_klines(base, symbol):
    path = "/api/v3/klines" if base == BASE_SPOT else "/fapi/v1/klines"
    data = get_json(base, path, {"symbol": symbol, "interval": INTERVAL, "limit": 220})
    now_ms = int(time.time() * 1000)
    return [row for row in data if int(row[6]) < now_ms]

def analyze(symbol):
    result = {"symbol": symbol, "spot": None, "futures": {}, "errors": []}
    try:
        rows = fetch_klines(BASE_SPOT, symbol)
        if len(rows) < 201:
            raise ValueError(f"Недостатньо закритих 4H свічок: {len(rows)}")
        closes = [float(x[4]) for x in rows]
        highs = [float(x[2]) for x in rows]
        lows = [float(x[3]) for x in rows]
        volumes = [float(x[5]) for x in rows]
        last = closes[-1]
        avg_vol = sum(volumes[-21:-1]) / 20
        vol_ratio = volumes[-1] / avg_vol if avg_vol else None
        result["spot"] = {
            "close": last,
            "ma20": sma(closes, 20), "ma50": sma(closes, 50),
            "ma100": sma(closes, 100), "ma200": sma(closes, 200),
            "rsi": rsi(closes), "volume": volumes[-1], "vol_ratio": vol_ratio,
            "support": min(lows[-20:]), "resistance": max(highs[-20:]),
            "change20": pct_change(closes[-21], last),
            "candle_close_utc": datetime.fromtimestamp(int(rows[-1][6])/1000, timezone.utc).strftime("%Y-%m-%d %H:%M")
        }
    except Exception as exc:
        result["errors"].append("Spot: " + str(exc))

    try:
        funding = get_json(BASE_FUT, "/fapi/v1/fundingRate", {"symbol": symbol, "limit": 1})
        result["futures"]["funding"] = float(funding[-1]["fundingRate"]) if funding else None
    except Exception as exc:
        result["futures"]["funding_error"] = str(exc)
    try:
        oi = get_json(BASE_FUT, "/fapi/v1/openInterest", {"symbol": symbol})
        result["futures"]["open_interest"] = float(oi["openInterest"])
    except Exception as exc:
        result["futures"]["oi_error"] = str(exc)
    return result

def main():
    symbols = ["BTCUSDT"] + [coin + "USDT" for coin in COINS]
    results = []
    for symbol in symbols:
        results.append(analyze(symbol))
        time.sleep(0.12)

    btc = results[0]["spot"]
    lines = [
        "# Звіт крипторинку — Binance 4H",
        "",
        f"Оновлено: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
        "У розрахунках використані лише закриті 4H свічки. MA — прості ковзні середні.",
        "",
        "| Актив | Ціна закриття | MA20 | MA50 | MA100 | MA200 | RSI | Обсяг | Обсяг / сер.20 | Підтримка | Опір | Δ20 свічок | Δ проти BTC | Funding | Open Interest | LONG-умова |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"
    ]
    btc_change = btc.get("change20") if btc else None
    btc_filter = bool(btc and btc["close"] > btc["ma20"] and btc["close"] > btc["ma50"])
    for item in results:
        s = item["spot"]
        f = item["futures"]
        if not s:
            lines.append(f"| {item['symbol']} | н/д | — | — | — | — | — | — | — | — | — | — | — | — | Дані недоступні |")
            for err in item["errors"]:
                lines.append(f"\n> {item['symbol']}: {err}")
            continue
        rel = None
        if item["symbol"] != "BTCUSDT" and btc and btc_change is not None and s["change20"] is not None:
            rel = s["change20"] - btc_change
        candidate = (item["symbol"] != "BTCUSDT" and btc_filter and
                     s["close"] > s["ma20"] and s["close"] > s["ma50"] and
                     s["rsi"] is not None and 50 <= s["rsi"] <= 70 and
                     s["vol_ratio"] is not None and s["vol_ratio"] >= 1.2 and
                     rel is not None and rel > 0)
        funding_text = fmt(f.get("funding"), 6) if f.get("funding") is not None else "н/д"
        oi_text = fmt(f.get("open_interest"), 2) if f.get("open_interest") is not None else "н/д"
        rel_text = "—" if rel is None else f"{rel:+.2f}%"
        lines.append(
            f"| {item['symbol']} | {fmt(s['close'], 6)} | {fmt(s['ma20'], 5)} | {fmt(s['ma50'], 5)} | "
            f"{fmt(s['ma100'], 5)} | {fmt(s['ma200'], 5)} | {fmt(s['rsi'], 1)} | "
            f"{fmt(s['volume'], 2)} | {fmt(s['vol_ratio'], 2)}x | {fmt(s['support'], 5)} | {fmt(s['resistance'], 5)} | "
            f"{fmt(s['change20'], 2)}% | {rel_text} | {funding_text} | {oi_text} | "
            f"{'Кандидат' if candidate else 'Немає підтвердження'} |"
        )
        if f.get("funding_error"):
            lines.append(f"\n> {item['symbol']} Futures funding: {f['funding_error']}")
        if f.get("oi_error"):
            lines.append(f"\n> {item['symbol']} Futures OI: {f['oi_error']}")

    lines += [
        "",
        "## Фільтр BTC",
        f"- BTC вище MA20 і MA50: **{'так' if btc_filter else 'ні / дані відсутні'}**.",
        "- LONG-кандидат: ціна вище MA20/MA50, RSI 50–70, обсяг не менше 1.2× середнього за попередні 20 закритих свічок, монета випереджає BTC за 20 свічок, і BTC вище MA20/MA50.",
        "- Це суворий технічний фільтр, а не прогноз і не рекомендація відкривати позицію.",
        "- Funding та Open Interest є поточними значеннями API; вони не є історичним рядом за 4H.",
        "",
        "Джерело: публічні Binance Spot market-data-only та USDⓈ-M Futures API. Н/д означає, що Binance не повернула дані для цього символу/ринку."
    ]
    report = "\n".join(lines) + "\n"
    with open("report.md", "w", encoding="utf-8") as file:
        file.write(report)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as file:
            file.write(report)
    print(report)
    if all(not item["spot"] for item in results):
        sys.exit("Не вдалося отримати Spot-дані для жодного активу.")

if __name__ == "__main__":
    main()
