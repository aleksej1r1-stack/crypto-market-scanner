from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def js_function(name):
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
            elif char == "\\\\":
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


class Task074StrategyChartLoadingTests(unittest.TestCase):
    def test_all_strategy_chart_requests_use_latest_binance_spot_page(self):
        fetch = js_function("fetchBinanceChartHistory")
        self.assertIn("https://data-api.binance.vision/api/v3/klines?", fetch)
        self.assertIn("const initialBars=1000", fetch)
        self.assertIn("endTime:String(endMs)", fetch)
        self.assertIn("latestCloseMs", fetch)
        self.assertNotIn("Promise.all(pages)", fetch)
        self.assertNotIn("signalStartMs", fetch)

    def test_old_signal_history_is_loaded_in_background_six_pages_at_a_time(self):
        batch = js_function("fetchSignalHistoryBackfillBatch")
        ensure = js_function("ensureChartHistoryForSignals")
        self.assertIn("page<6", batch)
        self.assertIn("Promise.all(urls.map", batch)
        self.assertIn("fetchSignalHistoryBackfillBatch", ensure)
        self.assertIn("while(request===state.chartRequest", ensure)
        self.assertIn("state.chartHistoryLoading=false", ensure)

    def test_backfill_keeps_current_viewport_and_rebuilds_real_markers(self):
        ensure = js_function("ensureChartHistoryForSignals")
        update = js_function("updateChartSeriesForHistory")
        builder = js_function("buildStrategySignalMarkers")
        self.assertIn("getVisibleLogicalRange()", ensure)
        self.assertIn("setVisibleLogicalRange({from:visible.from+added,to:visible.to+added})", ensure)
        self.assertIn("rebuildActiveChartMarkers()", update)
        self.assertIn("candleTimeAt(stamp)", builder)
        self.assertIn("const candle=candleByTime.get(time)", builder)
        self.assertIn("for(const event of normalizedEvents)addMarker(event.side,event.stamp,event.price)", builder)

    def test_native_strategy_timeframes_and_scalping_universe_are_preserved(self):
        matcher = js_function("strategySignalTimeframeMatches")
        setter = js_function("setStrategyChartInterval")
        self.assertIn("classic_4h:'4h'", matcher)
        self.assertIn("swing:'1d'", matcher)
        self.assertIn("scalping:'30m'", matcher)
        self.assertIn("classic_4h:'4h'", setter)
        self.assertIn("swing:'1d'", setter)
        self.assertIn("scalping:'30m'", setter)
        scanner = (ROOT / "scanner.py").read_text(encoding="utf-8")
        self.assertIn('SCALPING_SYMBOLS', scanner)
        scalping = (ROOT / "scalping_donchian.py").read_text(encoding="utf-8")
        self.assertIn('SCALPING_SYMBOLS = ("BTC", "ETH", "SOL")', scalping)

    def test_single_inline_script_and_no_strategy_calculation_or_workflow_changes(self):
        tags = re.findall(r"<script\\b([^>]*)>", HTML, re.I)
        self.assertEqual(sum(not re.search(r"\\bsrc=", tag, re.I) for tag in tags), 1)
        self.assertIn("state.strategyA=data.strategyA||null", HTML)
        self.assertIn("state.swing=data.swing||null", HTML)
        self.assertIn("state.scalping=data.scalping||null", HTML)


if __name__ == "__main__":
    unittest.main()
