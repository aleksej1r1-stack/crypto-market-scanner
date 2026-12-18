from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def function_body(name):
    start = HTML.index(f"function {name}(")
    opening = HTML.index("{", start)
    depth = 0
    quote = None
    escaped = False
    for index in range(opening, len(HTML)):
        char = HTML[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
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
                return HTML[start:index + 1]
    raise AssertionError(f"Unclosed JavaScript function: {name}")


class Task072StrategyChartStartupTests(unittest.TestCase):
    def test_strategy_selection_sets_native_interval_and_reloads_chart(self):
        setter = function_body("setStrategyChartInterval")
        self.assertIn("classic_4h:'4h'", setter)
        self.assertIn("swing:'1d'", setter)
        self.assertIn("scalping:'30m'", setter)
        start = HTML.index("document.querySelectorAll('[data-strategy-select]').forEach(button=>button.addEventListener")
        end = HTML.index("async function loadStrategyCatalog()", start)
        handler = HTML[start:end]
        self.assertIn("setStrategyChartInterval(selected.id)", handler)
        self.assertIn("render();drawChart()", handler)

    def test_strategy_selection_always_enables_strategy_arrows(self):
        prefs = function_body("applyIndicatorPreferences")
        self.assertIn("el.dataset.indicator==='strategySignals'?true", prefs)
        self.assertIn("syncIndicatorVisibility(false)", prefs)

    def test_old_signal_jump_hint_and_button_are_completely_removed(self):
        for stale in ("chartSignalHint", "chartSignalJump", "jumpToLatestChartSignal", "syncChartSignalHint", "Показати стрілку"):
            self.assertNotIn(stale, HTML)

    def test_initial_candle_request_loads_only_the_latest_closed_page(self):
        fetch = HTML[HTML.index("async function fetchBinanceChartHistory"):HTML.index("async function fetchOlderBinanceChartHistory")]
        self.assertIn("const initialBars=state.activeStrategyId==='scalping'&&interval==='30m'?240:1000", fetch)
        self.assertIn("const requestLimit=Math.min(1000,initialBars+1)", fetch)
        self.assertIn(".slice(-initialBars)", fetch)
        self.assertIn("endTime:String(endMs)", fetch)
        self.assertIn("state.chartHistoryOldestOpenMs=Number(raw[0][0])", fetch)
        self.assertIn("maxLatestAgeMs", fetch)
        self.assertNotIn("signalStartMs", fetch)
        self.assertNotIn("Promise.all(pages)", fetch)

    def test_signal_history_backfill_is_batched_after_chart_startup(self):
        backfill = function_body("fetchSignalHistoryBackfillBatch")
        ensure = function_body("ensureChartHistoryForSignals")
        self.assertIn("page<6", backfill)
        self.assertIn("Promise.all(urls.map", backfill)
        self.assertIn("fetchSignalHistoryBackfillBatch", ensure)
        self.assertIn("state.chartHistoryLoading=false", ensure)

    def test_all_three_chart_modes_position_the_latest_candles_on_open(self):
        medium = function_body("loadCandlestickChart")
        swing = function_body("loadSwingCandlestickChart")
        scalping = function_body("loadScalpingCandlestickChart")
        self.assertIn("positionLatestCandleCenter()", medium)
        self.assertIn("setBinanceCandleRange(chart,el,candles,48,360)", medium)
        self.assertIn("fitPriceChart(pc,el,candles,48,360)", swing)
        self.assertIn("fitPriceChart(pc,el,candles,50,360)", scalping)

    def test_markers_are_native_timeframe_only_and_rebuilt_for_full_loaded_history(self):
        matcher = function_body("strategySignalTimeframeMatches")
        builder = function_body("buildStrategySignalMarkers")
        loader = function_body("attachChartHistoryLoader")
        history = function_body("loadOlderChartHistory")
        self.assertIn("classic_4h:'4h'", matcher)
        self.assertIn("swing:'1d'", matcher)
        self.assertIn("scalping:'30m'", matcher)
        self.assertIn("Array.isArray(item.signal_history)", builder)
        self.assertIn("}).filter(Boolean).sort((a,b)=>a.stamp-b.stamp)", builder)
        self.assertIn("range.from<=preloadThreshold", loader)
        self.assertIn("rebuildActiveChartMarkers()", function_body("updateChartSeriesForHistory"))
        self.assertIn("state.chartCandles=merged.map", history)
        self.assertIn("ensureChartHistoryForSignals()", function_body("rebuildActiveChartMarkers"))
        backfill = function_body("ensureChartHistoryForSignals")
        self.assertIn("while(request===state.chartRequest", backfill)
        self.assertIn("fetchSignalHistoryBackfillBatch", backfill)

    def test_signal_history_backfill_covers_all_fifteen_coins_and_scalping_universe_is_unchanged(self):
        scanner = (ROOT / "scanner.py").read_text(encoding="utf-8")
        scalping = (ROOT / "scalping_donchian.py").read_text(encoding="utf-8")
        expected = 'COINS=["BTC","TAO","FET","RENDER","VIRTUAL","GRT","ETH","SOL","INJ","NEAR","APT","SEI","ACE","ZEC","APE"]'
        self.assertIn(expected, scanner)
        self.assertIn('SCALPING_SYMBOLS = ("BTC", "ETH", "SOL")', scalping)
        builder = function_body("buildStrategySignalMarkers")
        self.assertIn("source?.states?.[coin]", builder)
        self.assertNotIn("SCALPING_SYMBOLS", builder)
        self.assertIn("earliestStrategySignalTimeMs(state.selected", function_body("rebuildActiveChartMarkers"))

    def test_three_year_history_and_protected_structure_remain(self):
        self.assertIn("const CHART_HISTORY_DAYS=1096", HTML)
        tags = [part.split(">", 1)[0] for part in HTML.lower().split("<script")[1:]]
        self.assertEqual(sum("src=" not in tag for tag in tags), 1)
        self.assertIn("state.strategyA=data.strategyA||null", HTML)
        self.assertIn("state.swing=data.swing||null", HTML)
        self.assertIn("state.scalping=data.scalping||null", HTML)


if __name__ == "__main__":
    unittest.main()
