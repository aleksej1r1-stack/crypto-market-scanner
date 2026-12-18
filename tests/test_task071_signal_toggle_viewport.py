from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class Task071SignalToggleViewportTests(unittest.TestCase):
    def setUp(self):
        start = HTML.index("const indicatorMenuToggle=")
        end = HTML.index("$('chartSignalJump').addEventListener('click',jumpToLatestChartSignal)", start)
        self.handler = HTML[start:end]

    def test_strategy_signal_toggle_captures_current_visible_range(self):
        self.assertIn("el.dataset.indicator==='strategySignals'&&state.priceChart", self.handler)
        self.assertIn("getVisibleLogicalRange()", self.handler)

    def test_toggle_restores_same_chart_range_after_marker_update(self):
        self.assertIn("syncIndicatorVisibility(true)", self.handler)
        self.assertIn("requestAnimationFrame(()=>requestAnimationFrame(", self.handler)
        self.assertIn("state.priceChart===chartBeforeToggle", self.handler)
        self.assertIn("setVisibleLogicalRange(preserveViewport)", self.handler)

    def test_historical_signal_jump_remains_a_separate_explicit_action(self):
        self.assertIn("$('chartSignalJump').addEventListener('click',jumpToLatestChartSignal)", HTML)
        self.assertNotIn("jumpToLatestChartSignal", self.handler)

    def test_only_one_inline_application_script(self):
        tags = [part.split(">", 1)[0] for part in HTML.lower().split("<script")[1:]]
        self.assertEqual(sum("src=" not in tag for tag in tags), 1)


if __name__ == "__main__":
    unittest.main()
