from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class MobileChartTouchGestureTests(unittest.TestCase):
    def test_chart_surfaces_allow_native_vertical_page_scroll_and_pinch(self):
        self.assertRegex(
            HTML,
            r"#tradeCanvasMirror,#tradeCanvasMirror \.tcw-root,#tradeCanvasMirror canvas,\s*"
            r"#priceChart,#rsiChart,#macdChart,#adxChart,#kdjChart,#obvChart,#stochrsiChart,#cciChart"
            r"\{touch-action:pan-y;overscroll-behavior-x:contain;overscroll-behavior-y:auto\}",
        )

    def test_fallback_chart_keeps_horizontal_drag_and_yields_vertical_drag_to_page(self):
        options = re.search(r"function chartOptions\(el,height\).*", HTML)
        self.assertIsNotNone(options)
        self.assertIn("horzTouchDrag:true", options.group(0))
        self.assertIn("vertTouchDrag:false", options.group(0))

    def test_pinch_and_desktop_wheel_zoom_remain_enabled(self):
        options = re.search(r"function chartOptions\(el,height\).*", HTML)
        self.assertIsNotNone(options)
        self.assertIn("mouseWheel:true", options.group(0))
        self.assertIn("pinch:true", options.group(0))

    def test_tradecanvas_yields_vertical_touch_only_on_coarse_pointer_devices(self):
        self.assertIn("function tradeCanvasShouldYieldPageScroll(){return window.matchMedia?.('(pointer: coarse)').matches===true;}", HTML)
        self.assertIn("chartOptions:{pageScroll,density:'comfortable'", HTML)
        self.assertIn("chart.setPageScroll(pageScroll)", HTML)
        self.assertNotIn("chart.setPageScroll(false)", HTML)
        self.assertNotIn("pageScroll:false", HTML)

    def test_desktop_mouse_wheel_zoom_configuration_is_unchanged(self):
        self.assertIn("attachSmoothWheelZoom(host, chart)", (ROOT / "tests/tradecanvas-browser-smoke.mjs").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
