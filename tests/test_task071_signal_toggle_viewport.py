from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class Task071SignalToggleViewportTests(unittest.TestCase):
    def test_strategy_signal_toggle_captures_current_visible_range(self):
        handler = re.search(
            r"document\\.querySelectorAll\\('\[data-indicator\\]'\\)\\.forEach\\(el=>el\\.addEventListener\\('click',\\(\\)=>\\{(.*?)\\}\\)\\);",
            HTML,
        )
        self.assertIsNotNone(handler)
        self.assertIn("el.dataset.indicator==='strategySignals'&&state.priceChart", handler.group(1))
        self.assertIn("getVisibleLogicalRange()", handler.group(1))

    def test_strategy_signal_toggle_restores_same_chart_range_after_marker_update(self):
        handler_start = HTML.index("document.querySelectorAll('[data-indicator]')")
        handler_end = HTML.index("));", handler_start) + 3
        handler = HTML[handler_start:handler_end]
        self.assertIn("syncIndicatorVisibility(true)", handler)
        self.assertIn("requestAnimationFrame(()=>requestAnimationFrame(", handler)
        self.assertIn("state.priceChart===chartBeforeToggle", handler)
        self.assertIn("setVisibleLogicalRange(preserveViewport)", handler)

    def test_historical_signal_jump_remains_a_separate_explicit_action(self):
        self.assertIn("$('chartSignalJump').addEventListener('click',jumpToLatestChartSignal)", HTML)
        toggle_start = HTML.index("document.querySelectorAll('[data-indicator]')")
        toggle_end = HTML.index("));", toggle_start) + 3
        self.assertNotIn("jumpToLatestChartSignal", HTML[toggle_start:toggle_end])

    def test_only_one_inline_application_script(self):
        tags = re.findall(r"<script\\b([^>]*)>", HTML, re.I)
        self.assertEqual(sum(not re.search(r"\\bsrc=", tag, re.I) for tag in tags), 1)


if __name__ == "__main__":
    unittest.main()
