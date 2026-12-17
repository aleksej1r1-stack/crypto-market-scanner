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
        if char in ("'", '"'):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
    raise AssertionError(f"Unclosed JavaScript function: {name}")


class Task064ArrowsPhoneTests(unittest.TestCase):
    def test_medium_term_starts_at_four_hours_not_a_saved_daily_interval(self):
        state = HTML[HTML.index("const state="):HTML.index("const $=id=>")]
        self.assertIn("chartInterval:'4h'", state)
        self.assertNotIn("getItem('csp_chart_interval')", state)

    def test_each_active_strategy_keeps_its_required_interval(self):
        interval = js_function(HTML, "setStrategyChartInterval")
        self.assertIn("classic_4h:'4h'", interval)
        self.assertIn("swing:'1d'", interval)
        self.assertIn("scalping:'30m'", interval)
        self.assertIn("localStorage.setItem('csp_chart_interval',interval)", interval)

    def test_medium_term_subtitle_has_no_ma20_ma50_label(self):
        draw = js_function(HTML, "drawChart")
        self.assertNotIn("MA20 / MA50", draw)
        self.assertIn("Medium-term · daily SMA200 · RSI14", draw)
        self.assertNotIn("MA20 / MA50", HTML)
        self.assertNotIn("btcMa", HTML)

    def test_strategy_arrows_are_compact_and_labels_are_shown_on_selection(self):
        builder = js_function(HTML, "buildStrategySignalMarkers")
        self.assertIn("size:1", builder)
        self.assertNotIn("text:", builder)
        self.assertNotIn("compactLabels", builder)
        self.assertIn("function showChartSignalDetails(time)", HTML)

    def test_mobile_hint_uses_real_marker_and_jumps_to_its_candle(self):
        hint = js_function(HTML, "syncChartSignalHint")
        jump = js_function(HTML, "jumpToLatestChartSignal")
        apply = js_function(HTML, "applyChartMarkers")
        self.assertIn("state.chartSignalMarkers", hint)
        self.assertIn("getVisibleLogicalRange()", hint)
        self.assertIn("hint.dataset.markerTime=String(marker.time)", hint)
        self.assertIn("setVisibleLogicalRange", jump)
        self.assertIn("candles.findIndex(c=>c.time===time)", jump)
        self.assertIn("syncChartSignalHint()", apply)
        self.assertIn('id="chartSignalHint"', HTML)
        self.assertIn("@media(max-width:600px){.chart-signal-hint:not([hidden]){display:flex}}", HTML)

    def test_signal_hint_obeys_the_existing_signal_visibility_toggle(self):
        hint = js_function(HTML, "syncChartSignalHint")
        apply = js_function(HTML, "applyChartMarkers")
        self.assertIn("toggle.getAttribute('aria-pressed')!=='true'", hint)
        self.assertIn("setMarkers(showSignals&&timeframeMatches?", apply)

    def test_jump_button_is_wired_and_only_one_inline_script_remains(self):
        self.assertIn("$('chartSignalJump').addEventListener('click',jumpToLatestChartSignal)", HTML)
        tags = re.findall(r"<script\b([^>]*)>", HTML, re.I)
        self.assertEqual(sum(not re.search(r"\bsrc=", tag, re.I) for tag in tags), 1)

    def test_chart_and_history_controls_remain_present(self):
        self.assertIn("attachChartHistoryLoader", HTML)
        self.assertIn("loadOlderChartHistory", HTML)
        self.assertIn('data-chart-interval="4h"', HTML)
        self.assertIn('data-indicator="strategySignals"', HTML)


if __name__ == "__main__":
    unittest.main()
