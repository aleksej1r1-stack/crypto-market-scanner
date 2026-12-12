#!/usr/bin/env python3
"""Read-only diagnostic of CMC active ticker mappings for the scanner's 16 assets."""
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

SYMBOLS = ["BTC", "TAO", "FET", "RENDER", "VIRTUAL", "GRT", "ETH", "SOL",
           "INJ", "NEAR", "APT", "SEI", "ACE", "ZEC", "IRYS", "APE"]

def cmc_get(path, params, key):
    url = "https://pro-api.coinmarketcap.com" + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={
        "X-CMC_PRO_API_KEY": key,
        "Accept": "application/json",
        "User-Agent": "CryptoMarketScanner/3.0"
    })
    with urllib.request.urlopen(req, timeout=25) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if payload.get("status", {}).get("error_code", 0):
        raise RuntimeError(payload["status"].get("error_message", "CMC API error"))
    return payload.get("data") or []

def main():
    key = os.environ.get("CMC_API_KEY", "").strip()
    if not key:
        raise SystemExit("CMC_API_KEY is not configured")
    rows = cmc_get("/v1/cryptocurrency/map", {
        "symbol": ",".join(SYMBOLS),
        "listing_status": "active",
        "limit": 5000,
        "aux": "is_active"
    }, key)
    matches = {symbol: [] for symbol in SYMBOLS}
    for row in rows:
        symbol = str(row.get("symbol", "")).upper()
        if symbol in matches and row.get("is_active") in (1, True):
            matches[symbol].append(row)

    ids = sorted({int(row["id"]) for group in matches.values() for row in group if row.get("id")})
    quotes = {}
    if ids:
        quote_rows = cmc_get("/v2/cryptocurrency/quotes/latest", {
            "id": ",".join(map(str, ids)), "convert": "USD"
        }, key)
        for key_id, value in quote_rows.items():
            coin = value[0] if isinstance(value, list) and value else value
            if isinstance(coin, dict):
                quotes[str(key_id)] = coin

    lines = [
        "## CoinMarketCap mapping audit — 16 scanner assets",
        "",
        "| Ticker | Active CMC matches | CMC ID / name | Rank | Market cap USD | Volume 24h USD | Result |",
        "|---|---:|---|---:|---:|---:|---|"
    ]
    for symbol in SYMBOLS:
        group = matches[symbol]
        if not group:
            lines.append(f"| {symbol} | 0 | — | — | — | — | NO ACTIVE MATCH |")
            continue
        for row in group:
            coin_id = str(row.get("id", ""))
            coin = quotes.get(coin_id, {})
            usd = ((coin.get("quote") or {}).get("USD") or {})
            valid = int(coin.get("id") or 0) == int(row.get("id") or 0) and str(coin.get("symbol", "")).upper() == symbol
            cap = usd.get("market_cap")
            volume = usd.get("volume_24h")
            fmt = lambda value: f"{value:,.2f}" if isinstance(value, (int, float)) else "—"
            result = "UNIQUE / VALID" if len(group) == 1 and valid else ("AMBIGUOUS" if len(group) > 1 else "QUOTE MISMATCH")
            lines.append(f"| {symbol} | {len(group)} | {coin_id} / {row.get('name', '—')} | {coin.get('cmc_rank', '—')} | {fmt(cap)} | {fmt(volume)} | {result} |")
    lines += ["", f"Active mapping rows returned: {len(rows)} · unique quote IDs queried: {len(ids)}.",
              "This audit is read-only. It does not change scanner data or expose the API key."]
    report = "\n".join(lines) + "\n"
    print(report)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(report)

if __name__ == "__main__":
    main()
