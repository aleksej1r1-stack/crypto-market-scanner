import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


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


class Task065CompactSignalMarkerTests(unittest.TestCase):
    def test_strategy_markers_are_small_and_have_no_permanent_text(self):
        builder = js_function(HTML, "buildStrategySignalMarkers")
        self.assertIn("size:1", builder)
        self.assertNotIn("text:", builder)
        self.assertNotIn("compactLabels", builder)
        self.assertIn("LONG:{position:'belowBar',color:'#35d49a',shape:'arrowUp'}", builder)
        self.assertIn("EXIT:{position:'aboveBar',color:'#ff647c',shape:'arrowDown'}", builder)
        self.assertIn("HOLD:{position:'aboveBar',color:'#f6c65b',shape:'arrowDown'}", builder)

    def test_signal_details_are_kept_separate_from_chart_markers(self):
        builder = js_function(HTML, "buildStrategySignalMarkers")
        details = js_function(HTML, "showChartSignalDetails")
        self.assertIn("details.push({time,side,price})", builder)
        self.assertIn("state.chartSignalDetails=details", builder)
        self.assertIn("filter(signal=>signal.time===Number(time))", details)
        self.assertIn("signal.side", details)
        self.assertIn("fmtPrice(signal.price,state.selected)", details)
        self.assertIn("panel.hidden=false", details)

    def test_signal_tap_preserves_existing_candle_information(self):
        binder = js_function(HTML, "bindCandleInfoToChart")
        self.assertIn("showCandleInfo(candle)", binder)
        self.assertIn("showChartSignalDetails(time)", binder)
        self.assertIn('id="chartSignalDetails"', HTML)
        self.assertIn("chart-signal-details[hidden]", HTML)

    def test_only_active_strategy_source_is_used(self):
        builder = js_function(HTML, "buildStrategySignalMarkers")
        self.assertIn("state.activeStrategyId==='classic_4h'?state.strategyA", builder)
        self.assertIn("state.activeStrategyId==='swing'?state.swing", builder)
        self.assertIn("state.activeStrategyId==='scalping'?state.scalping", builder)
        self.assertIn("state.chartSignalDetails=[]", builder)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_signal_visibility_toggle_remains_without_a_separate_jump_hint(self):
        apply = js_function(HTML, "applyChartMarkers")
        self.assertIn("setMarkers(showSignals&&timeframeMatches?", apply)
        for stale in ("chartSignalHint", "chartSignalJump", "jumpToLatestChartSignal", "syncChartSignalHint"):
            self.assertNotIn(stale, HTML)

    def test_one_inline_script_and_existing_history_loader_remain(self):
        tags = re.findall(r"<script\b([^>]*)>", HTML, re.I)
        self.assertEqual(sum(not re.search(r"\bsrc=", tag, re.I) for tag in tags), 1)
        self.assertIn("attachChartHistoryLoader", HTML)
        self.assertIn("loadOlderChartHistory", HTML)
        self.assertIn('data-indicator="strategySignals"', HTML)

if __name__ == "__main__":
    unittest.main()
