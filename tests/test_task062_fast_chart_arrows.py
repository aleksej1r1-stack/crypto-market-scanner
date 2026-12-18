from pathlib import Path
import re
import unittest


HTML = Path("index.html").read_text(encoding="utf-8")


def function_body(source, name, next_name=None, asynchronous=False):
    prefix = "async function " if asynchronous else "function "
    start = source.index(f"{prefix}{name}(")
    opening = source.index("{", start)
    depth = 0
    quote = None
    escaped = False
    for index in range(opening, len(source)):
        char = source[index]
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
                return source[start:index + 1]
    raise AssertionError(f"Unclosed JavaScript function: {name}")


class Task062FastChartArrowsTests(unittest.TestCase):
    def test_initial_request_loads_one_recent_page_not_three_years(self):
        body = function_body(HTML, "fetchBinanceChartHistory", "fetchOlderBinanceChartHistory", True)
        self.assertIn("const initialBars=state.activeStrategyId==='scalping'&&interval==='30m'?240:1000", body)
        self.assertIn("const requestLimit=Math.min(1000,initialBars+1)", body)
        self.assertIn("limit:String(requestLimit)", body)
        self.assertIn(".slice(-initialBars)", body)
        latest_page = body[body.index("if(initialBars>0)"):body.index("}else{")]
        self.assertNotIn("startTime:String(startMs)", latest_page)
        self.assertIn("endTime:String(endMs)", latest_page)
        self.assertIn("endMs-1000*intervalMs", body)
        self.assertNotIn("while(cursor", body)
        self.assertNotIn("page>=64", body)
        self.assertIn("state.chartHistoryStartMs=historyStartMs", body)
        self.assertIn("requiredSignalTimeMs", body)
        self.assertNotIn("signalStartMs", body)
        backfill = function_body(HTML, "fetchSignalHistoryBackfillBatch")
        self.assertIn("page<6", backfill)
        self.assertIn("Promise.all(urls.map", backfill)

    def test_three_year_history_is_fetched_in_bounded_older_chunks(self):
        body = function_body(HTML, "fetchOlderBinanceChartHistory", "appendChartHistoryRange", True)
        self.assertIn("pageSize=1000", body)
        self.assertIn("limit:String(pageSize)", body)
        self.assertIn("beforeOpenMs-pageSize*intervalMs", body)
        self.assertIn("endTime:String(endMs)", body)
        self.assertIn("beforeOpenMs-1", body)
        self.assertIn("Number(row[0])<beforeOpenMs", body)
        self.assertIn("Number(row[0])>=historyStartMs", body)
        self.assertIn("CHART_HISTORY_DAYS=1096", HTML)
        self.assertIn("64000*intervalMs", HTML)

    def test_old_history_loads_only_when_user_scrolls_near_the_left_edge(self):
        body = function_body(HTML, "attachChartHistoryLoader", "buildStrategySignalMarkers")
        self.assertIn("subscribeVisibleLogicalRangeChange", body)
        self.assertIn("const visibleBars=Math.max(1,range.to-range.from)", body)
        self.assertIn("const preloadThreshold=Math.max(180,Math.ceil(visibleBars*.75))", body)
        self.assertIn("range.from<=preloadThreshold", body)
        self.assertIn("loadOlderChartHistory(chart,coin,interval,request)", body)
        self.assertEqual(HTML.count("attachChartHistoryLoader(pc,coin,interval,request)"), 3)

    def test_prepend_preserves_viewport_and_updates_candles_indicators_and_arrows(self):
        body = function_body(HTML, "loadOlderChartHistory", "attachChartHistoryLoader", True)
        self.assertIn("new Map()", body)
        self.assertIn("state.candleSeries?.setData(state.chartCandles)", body)
        self.assertIn("visible.from+added", body)
        self.assertIn("visible.to+added", body)
        self.assertIn("updateChartSeriesForHistory()", body)
        self.assertIn("state.chartSignalMarkers=buildStrategySignalMarkers", HTML)
        update = function_body(HTML, "updateChartSeriesForHistory", "loadOlderChartHistory")
        for key in ("swingDonchianHigh", "scalpingDonchianHigh", "ma20", "rsi", "macdHist", "adx"):
            self.assertIn(key, update)

    def test_strategy_markers_are_rebuilt_after_scanner_data_arrives(self):
        body = function_body(HTML, "refresh", "updateAnalysisFreshness", True)
        assign = body.index("state.strategyA=data.strategyA||null")
        rebuild = body.index("rebuildActiveChartMarkers()")
        self.assertLess(assign, rebuild)
        helper = function_body(HTML, "rebuildActiveChartMarkers", "syncIndicatorVisibility")
        self.assertIn("applyChartMarkers()", helper)
        marker = function_body(HTML, "buildStrategySignalMarkers", "applyChartMarkers")
        self.assertEqual(marker.count("addMarker('HOLD'"), 1)
        self.assertIn("Array.isArray(item.signal_history)", marker)
        self.assertIn("earliestStrategySignalTimeMs", HTML)
        self.assertIn("ensureChartHistoryForSignals", HTML)

    def test_live_updates_do_not_discard_previously_loaded_history(self):
        body = function_body(HTML, "connectChartKline", "refreshLiveChartIndicators")
        self.assertNotIn("raw.shift()", body)
        self.assertNotIn("candles.shift()", body)
        self.assertNotIn("raw.length>500", body)
        self.assertIn("state.candleSeries?.update(candle)", body)
        self.assertIn("refreshLiveChartIndicators(time)", body)

    def test_three_chart_modes_keep_strategy_rules_and_single_inline_script(self):
        for name, end in (
            ("loadScalpingCandlestickChart", "loadSwingCandlestickChart"),
            ("loadSwingCandlestickChart", "loadCandlestickChart"),
        ):
            body = function_body(HTML, name, end, True)
            self.assertIn("fetchBinanceChartHistory(coin,interval,request,earliestStrategySignalTimeMs(coin,interval))", body)
            self.assertIn("attachChartHistoryLoader(pc,coin,interval,request)", body)
        medium = function_body(HTML, "loadCandlestickChart", "updateAnalysisFreshness", True)
        self.assertIn("fetchBinanceChartHistory(coin,interval,request,earliestStrategySignalTimeMs(coin,interval))", medium)
        self.assertIn("attachChartHistoryLoader(pc,coin,interval,request)", medium)
        tags = re.findall(r'<script\b([^>]*)>', HTML, re.I)
        self.assertEqual(sum(not re.search(r'\bsrc=', tag, re.I) for tag in tags), 1)
        self.assertIn("strategy_a_common_close_ms", Path("scanner.py").read_text(encoding="utf-8"))
        self.assertIn("calculate_strategy_a_state", Path("strategy_a.py").read_text(encoding="utf-8"))
        self.assertIn("calculate_swing_state", Path("swing_donchian.py").read_text(encoding="utf-8"))
        self.assertIn("calculate_scalping_state", Path("scalping_donchian.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
