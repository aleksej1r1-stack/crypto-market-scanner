from pathlib import Path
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
        if char in ("'", '"') or char == chr(96):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return HTML[start:index + 1]
    raise AssertionError(f"Unclosed JavaScript function: {name}")


class Task085IndicatorToggleViewportTests(unittest.TestCase):
    def test_indicator_toggle_actions_capture_and_restore_the_price_chart_viewport(self):
        helper = function_body("runWithPreservedChartViewport")
        self.assertIn("getVisibleLogicalRange()", helper)
        self.assertIn("state.chartSyncing=true", helper)
        self.assertIn("resizeChartPanels()", helper)
        self.assertIn("setVisibleLogicalRange(range)", helper)
        self.assertIn("state.priceChart!==price", helper)
        self.assertIn("runWithPreservedChartViewport(()=>", HTML)

    def test_resize_preserves_the_original_range_and_prevents_feedback_sync(self):
        resize = function_body("resizeChartPanels")
        self.assertIn("const price=state.priceChart,range=price?.timeScale().getVisibleLogicalRange()", resize)
        self.assertIn("state.chartSyncing=true", resize)
        self.assertIn("setVisibleLogicalRange(range)", resize)
        self.assertIn("state.chartTimeScaleCharts", resize)
        self.assertIn("finally{state.chartSyncing=wasSyncing;}", resize)

    def test_new_extra_panel_inherits_price_range_instead_of_fitting_content(self):
        render = function_body("renderExtraChart")
        self.assertIn("const priceRange=state.priceChart?.timeScale().getVisibleLogicalRange()", render)
        self.assertIn("chart.timeScale().setVisibleLogicalRange(priceRange)", render)
        self.assertIn("syncChartTimeScales([state.priceChart,chart])", render)
        self.assertNotIn("fitContent()", render)

    def test_all_independent_lower_panels_remain_in_the_existing_alignment_group(self):
        resize = function_body("resizeChartPanels")
        for panel in ("rsiChart", "macdChart", "adxChart", "kdjChart", "obvChart", "stochrsiChart", "cciChart"):
            self.assertIn(panel, resize)
        self.assertIn("syncRsiChartToPrice()", resize)
        self.assertIn("syncMacdChartToPrice()", resize)
        self.assertIn("syncExtraChartToPrice()", resize)

    def test_saved_indicator_preferences_use_the_same_viewport_safe_toggle_path(self):
        self.assertIn("function applyIndicatorPreferences()", HTML)
        self.assertIn("syncIndicatorVisibility(false)", function_body("applyIndicatorPreferences"))
        self.assertIn("function syncIndicatorVisibility(", HTML)
        self.assertIn("function runWithPreservedChartViewport(", HTML)

    def test_one_inline_application_script_and_strategy_logic_remain_present(self):
        tags = [part.split(">", 1)[0] for part in HTML.lower().split("<script")[1:]]
        self.assertEqual(sum("src=" not in tag for tag in tags), 1)
        self.assertIn("function buildStrategySignalMarkers", HTML)
        self.assertIn("function strategySignalTimeframeMatches", HTML)


if __name__ == "__main__":
    unittest.main()
