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
        if char in ("'", '"'):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return HTML[start:index + 1]
    raise AssertionError(f"Unclosed JavaScript function: {name}")


class Task068CorrectArrowsDisplayTests(unittest.TestCase):
    def test_history_prefetch_starts_before_the_viewport_reaches_the_edge(self):
        loader = function_body("attachChartHistoryLoader")
        self.assertIn("const visibleBars=Math.max(1,range.to-range.from)", loader)
        self.assertIn("const preloadThreshold=Math.max(180,Math.ceil(visibleBars*.75))", loader)
        self.assertIn("if(range.from<=preloadThreshold)loadOlderChartHistory(chart,coin,interval,request)", loader)
        self.assertNotIn("range.from<=45", loader)

    def test_prepend_rebuilds_markers_from_the_complete_active_strategy_history(self):
        history = function_body("loadOlderChartHistory")
        series = function_body("updateChartSeriesForHistory")
        builder = function_body("buildStrategySignalMarkers")
        self.assertIn("state.chartCandles=merged.map", history)
        self.assertIn("state.candleSeries?.setData(state.chartCandles)", history)
        self.assertIn("rebuildActiveChartMarkers()", series)
        self.assertIn("Array.isArray(item.signal_history)", builder)
        self.assertIn("for(const event of normalizedEvents)addMarker(event.side,event.stamp,event.price)", builder)
        self.assertEqual(builder.count("addMarker('HOLD'"), 1)

    def test_each_strategy_selection_keeps_its_native_timeframe(self):
        matcher = function_body("strategySignalTimeframeMatches")
        setter = function_body("setStrategyChartInterval")
        self.assertIn("classic_4h:'4h'", matcher)
        self.assertIn("swing:'1d'", matcher)
        self.assertIn("scalping:'30m'", matcher)
        self.assertIn("state.chartInterval=interval", setter)
        self.assertIn("setStrategyChartInterval(selected.id)", HTML)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_markers_are_hidden_on_non_native_intervals(self):
        apply = function_body("applyChartMarkers")
        self.assertIn("strategySignalTimeframeMatches(state.activeStrategyId,interval)", apply)
        self.assertIn("setMarkers(showSignals&&timeframeMatches?", apply)

    def test_one_inline_script_and_no_strategy_rule_or_workflow_changes(self):
        tags = re.findall(r"<script\b([^>]*)>", HTML, re.I)
        self.assertEqual(sum(not re.search(r"\bsrc=", tag, re.I) for tag in tags), 1)
        self.assertIn("state.strategyA=data.strategyA||null", HTML)
        self.assertIn("state.swing=data.swing||null", HTML)
        self.assertIn("state.scalping=data.scalping||null", HTML)


if __name__ == "__main__":
    unittest.main()
