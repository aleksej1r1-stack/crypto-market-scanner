from pathlib import Path
import re
import json
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
EXPECTED_COINS = ["BTC", "TAO", "FET", "RENDER", "VIRTUAL", "GRT", "ETH", "SOL", "INJ", "NEAR", "APT", "SEI", "ACE", "ZEC", "APE"]


def js_function(source, name):
    start = source.index(f"function {name}(")
    opening = source.index("{", start)
    depth = 0
    quote = None
    escaped = False
    for index in range(opening, len(source)):
        char = source[index]
        if quote:
            if escaped:
                escaped = False
            elif char == chr(92):
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ("'", '"', "`"):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
    raise AssertionError(f"Unclosed JavaScript function: {name}")


class Task075SignalCandlePriceAlignmentTests(unittest.TestCase):
    def test_every_tracked_coin_maps_only_to_its_binance_spot_usdt_pair(self):
        expected = "const COINS=[" + ",".join(repr(coin) for coin in EXPECTED_COINS) + "];"
        self.assertIn(expected, HTML)
        helper = js_function(HTML, "binanceSpotSymbolForCoin")
        script = """
const fs = require("fs");
const COINS = %s;
const source = fs.readFileSync(0, 'utf8');
const mapCoin = new Function('COINS', source + '; return binanceSpotSymbolForCoin;')(COINS);
for (const coin of COINS) {
  if (mapCoin(coin) !== coin + 'USDT') throw new Error(coin + ' mapped to wrong Binance pair');
}
for (const wrong of ['BTCB', 'XBT', 'BTCUSD', '']) {
  let rejected = false;
  try { mapCoin(wrong); } catch (_) { rejected = true; }
  if (!rejected) throw new Error('accepted untracked symbol ' + wrong);
}
console.log('15 Binance Spot pairs verified');
""" % EXPECTED_COINS
        result = subprocess.run(["node", "-e", script], input=helper, text=True, capture_output=True, check=True)
        self.assertIn("15 Binance Spot pairs verified", result.stdout)

    def test_historical_signal_price_matches_its_own_binance_candle_not_the_latest_candle(self):
        symbol = js_function(HTML, "binanceSpotSymbolForCoin")
        candle = js_function(HTML, "binanceKlineToChartCandle")
        price_check = js_function(HTML, "signalPriceMatchesCandle")
        matcher = js_function(HTML, "strategySignalTimeframeMatches")
        builder = js_function(HTML, "buildStrategySignalMarkers")
        script = r'''const fs=require('fs');
const [symbolSource,candleSource,priceSource,matcherSource,builderSource]=fs.readFileSync(0,'utf8').split('TASK075_PART_');
const symbols=['BTC','TAO','FET','RENDER','VIRTUAL','GRT','ETH','SOL','INJ','NEAR','APT','SEI','ACE','ZEC','APE'];
const mapCoin=new Function('COINS',symbolSource+';return binanceSpotSymbolForCoin')(symbols);
const toCandle=new Function(candleSource+';return binanceKlineToChartCandle')();
const priceMatches=new Function(priceSource+';return signalPriceMatchesCandle')();
const timeframeMatches=new Function(matcherSource+';return strategySignalTimeframeMatches')();
const makeBuilder=new Function('state','fmtPrice','signalPriceMatchesCandle','strategySignalTimeframeMatches','return ('+builderSource+')');
if(mapCoin('BTC')!=='BTCUSDT'||mapCoin('ETH')!=='ETHUSDT'||mapCoin('SOL')!=='SOLUSDT')throw Error('wrong strategy market symbol');
const fixtures=[
 {id:'classic_4h',key:'strategyA',interval:'4h',row:[1790582400000,'82966','83160.33','82597.55','83082.54','1',1790596799999],time:'2026-09-28T11:59:59.999Z',price:83082.54},
 {id:'swing',key:'swing',interval:'1d',row:[1793232000000,'81343.51','81971','77910','77991.89','1',1793318399999],time:'2026-10-29T23:59:59.999Z',price:77991.89},
 {id:'scalping',key:'scalping',interval:'30m',row:[1792632600000,'83780.38','83780.38','83403.64','83403.66','1',1792634399999],time:'2026-10-22T01:59:59.999Z',price:83403.66}
];
for(const f of fixtures){
 const bar=toCandle(f.row);
 if(!priceMatches(f.price,bar.close))throw Error(f.key+' historical signal does not match same-time Binance close');
 if(priceMatches(f.price,44743))throw Error(f.key+' incorrectly matched the unrelated latest candle');
 const state={activeStrategyId:f.id,chartSignalDetails:[],strategyA:{states:{}},swing:{states:{}},scalping:{states:{}}};
 state[f.key].states.BTC={status:'NEUTRAL',signal_history:[{side:'EXIT',time:f.time,price:f.price}]};
 const markers=makeBuilder(state,()=>'',priceMatches,timeframeMatches)('BTC',[bar],f.interval);
 if(markers.length!==1)throw Error(f.key+' historical arrow was not placed on its matching candle');
 const detail=state.chartSignalDetails[0];
 if(detail.time!==bar.time||detail.candleClose!==f.price||detail.priceMatchesCandle!==true)throw Error(f.key+' marker/candle price diagnostic failed');
}
if(priceMatches(83082.54,44743))throw Error('regression: latest-vs-historical price mismatch was not detected');
console.log('3 historical signal candles match; wrong latest-candle comparison rejected');
'''
        source = "TASK075_PART_".join([symbol, candle, price_check, matcher, builder])
        result = subprocess.run(["node", "-e", script], input=source, text=True, capture_output=True, check=True)
        self.assertIn("3 historical signal candles match", result.stdout)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_all_strategy_charts_use_the_same_validated_binance_spot_ohlc_mapping(self):
        fetch = js_function(HTML, "fetchBinanceChartHistory")
        older = js_function(HTML, "fetchOlderBinanceChartHistory")
        signal_backfill = js_function(HTML, "fetchSignalHistoryBackfillBatch")
        medium = js_function(HTML, "loadCandlestickChart")
        swing = js_function(HTML, "loadSwingCandlestickChart")
        scalping = js_function(HTML, "loadScalpingCandlestickChart")
        websocket = js_function(HTML, "connectChartKline")
        for body in (fetch, older, signal_backfill):
            self.assertIn("binanceSpotSymbolForCoin(coin)", body)
            self.assertIn("data-api.binance.vision/api/v3/klines", body)
        self.assertIn("binanceSpotSymbolForCoin(coin).toLowerCase()", websocket)
        for body in (medium, swing, scalping):
            self.assertIn("raw.map(binanceKlineToChartCandle)", body)
            self.assertIn("buildStrategySignalMarkers(coin,candles,interval)", body)
        self.assertEqual(HTML.count("merged.map(binanceKlineToChartCandle)"), 2)
        self.assertIn("return{time:Math.floor(openTime/1000),open,high,low,close}", js_function(HTML, "binanceKlineToChartCandle"))

    def test_switching_charts_cannot_leave_signal_history_loading_locked(self):
        clear = js_function(HTML, "clearChartForPendingLoad")
        ensure = js_function(HTML, "ensureChartHistoryForSignals")
        self.assertIn("state.chartSignalHistoryLoading=false", clear)
        self.assertIn("state.chartSignalHistoryRequest=null", clear)
        self.assertIn("state.chartSignalHistoryRequest=request", ensure)
        self.assertIn("if(state.chartSignalHistoryRequest===request)", ensure)
        self.assertIn("state.chartSignalHistoryRequest=null", ensure)
        self.assertIn("state.chartHistoryLoading=false", ensure)
        self.assertIn("state.chartHistoryLoading", ensure.split("return;")[0])

    def test_native_timeframes_universe_single_inline_script_and_protected_scope(self):
        self.assertIn("classic_4h:'4h'", js_function(HTML, "strategySignalTimeframeMatches"))
        self.assertIn("swing:'1d'", js_function(HTML, "strategySignalTimeframeMatches"))
        self.assertIn("scalping:'30m'", js_function(HTML, "strategySignalTimeframeMatches"))
        self.assertIn('SCALPING_SYMBOLS = ("BTC", "ETH", "SOL")', (ROOT / "scalping_donchian.py").read_text(encoding="utf-8"))
        self.assertIn("const CHART_HISTORY_DAYS=1096", HTML)
        tags = HTML.lower().split("<script")[1:]
        self.assertEqual(sum("src=" not in tag.split(">", 1)[0] for tag in tags), 1)
        self.assertIn("state.strategyA=data.strategyA||null", HTML)
        self.assertIn("state.swing=data.swing||null", HTML)
        self.assertIn("state.scalping=data.scalping||null", HTML)


class Task075LiveBinanceSpotDataTests(unittest.TestCase):
    BASE = "https://data-api.binance.vision"
    INTERVALS = {
        "4h": (4 * 60 * 60 * 1000, 8 * 60 * 60 * 1000),
        "1d": (24 * 60 * 60 * 1000, 48 * 60 * 60 * 1000),
        "30m": (30 * 60 * 1000, 90 * 60 * 1000),
    }

    @classmethod
    def _get_json(cls, url):
        import time
        from urllib.error import HTTPError, URLError
        from urllib.request import Request, urlopen
        last_error = None
        for attempt in range(3):
            try:
                request = Request(url, headers={"Accept": "application/json", "User-Agent": "CryptoScanner-TASK075/1.0"})
                with urlopen(request, timeout=20) as response:
                    return json.loads(response.read().decode("utf-8"))
            except HTTPError as exc:
                last_error = exc
                if exc.code not in (408, 425, 429, 500, 502, 503, 504) or attempt == 2:
                    raise
                time.sleep(min(2 ** attempt, 5))
            except (URLError, TimeoutError) as exc:
                last_error = exc
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        raise RuntimeError(f"Binance request failed: {last_error}")

    def test_latest_closed_candles_for_all_assets_match_live_binance_spot_tickers(self):
        import concurrent.futures
        import time
        from urllib.parse import urlencode

        pairs = [coin + "USDT" for coin in EXPECTED_COINS]
        ticker_url = self.BASE + "/api/v3/ticker/price?" + urlencode({"symbols": json.dumps(pairs, separators=(",", ":"))})
        tickers = self._get_json(ticker_url)
        self.assertIsInstance(tickers, list)
        ticker_map = {row["symbol"]: float(row["price"]) for row in tickers}
        self.assertEqual(set(ticker_map), set(pairs))

        checks = [(coin, interval) for coin in EXPECTED_COINS for interval in ("4h", "1d")]
        checks += [(coin, "30m") for coin in ("BTC", "ETH", "SOL")]

        def check(pair, interval):
            interval_ms, max_age_ms = self.INTERVALS[interval]
            url = self.BASE + "/api/v3/klines?" + urlencode({
                "symbol": pair, "interval": interval, "limit": "3"
            })
            rows = self._get_json(url)
            now_ms = int(time.time() * 1000)
            closed = [row for row in rows if int(row[6]) <= now_ms]
            if not closed:
                raise AssertionError(f"{pair} {interval}: no closed Binance candle")
            last = closed[-1]
            open_time, close_time = int(last[0]), int(last[6])
            prices = [float(last[index]) for index in (1, 2, 3, 4)]
            opening, high, low, close = prices
            if not (all(value > 0 for value in prices) and high >= max(opening, close, low) and low <= min(opening, close, high)):
                raise AssertionError(f"{pair} {interval}: malformed OHLC {prices}")
            age_ms = now_ms - close_time
            if age_ms < 0 or age_ms > max_age_ms:
                raise AssertionError(f"{pair} {interval}: stale last closed candle, age_ms={age_ms}")
            market = ticker_map[pair]
            divergence = abs(close - market) / market
            if divergence > 0.25:
                raise AssertionError(f"{pair} {interval}: candle close {close} differs from live Binance Spot ticker {market} by {divergence:.1%}")
            return (pair, interval, close, market, age_ms, open_time)

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda item: check(item[0] + "USDT", item[1]), checks))

        for pair, interval, close, market, age_ms, open_time in sorted(results):
            print(f"TASK075 LIVE {pair} {interval} candle_close={close:.10g} ticker={market:.10g} age_min={age_ms / 60000:.1f} open_ms={open_time}")
        self.assertEqual(len(results), 33)
        self.assertEqual({row[0] for row in results if row[1] == "4h"}, set(pairs))
        self.assertEqual({row[0] for row in results if row[1] == "1d"}, set(pairs))
        self.assertEqual({row[0] for row in results if row[1] == "30m"}, {"BTCUSDT", "ETHUSDT", "SOLUSDT"})


if __name__ == "__main__":
    unittest.main()
