from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class MobileChartTouchGestureTests(unittest.TestCase):
    def test_tradecanvas_and_fallback_chart_surfaces_capture_touch(self):
        self.assertRegex(
            HTML,
            r"#tradeCanvasMirror,#tradeCanvasMirror \.tcw-root,#tradeCanvasMirror canvas,\s*"
            r"#priceChart,#rsiChart,#macdChart,#adxChart,#kdjChart,#obvChart,#stochrsiChart,#cciChart"
            r"\{touch-action:none;overscroll-behavior:contain\}",
        )

    def test_fallback_chart_keeps_both_touch_pan_axes(self):
        options = re.search(r"function chartOptions\(el,height\)\{return\{.*?\}\}", HTML)
        self.assertIsNotNone(options)
        self.assertIn("horzTouchDrag:true", options.group(0))
        self.assertIn("vertTouchDrag:true", options.group(0))

    def test_pinch_and_desktop_wheel_zoom_remain_enabled(self):
        options = re.search(r"function chartOptions\(el,height\)\{return\{.*?\}\}", HTML)
        self.assertIsNotNone(options)
        self.assertIn("mouseWheel:true", options.group(0))
        self.assertIn("pinch:true", options.group(0))

    def test_tradecanvas_keeps_page_scroll_disabled_and_uses_native_chart_controls(self):
        self.assertIn("chart.setPageScroll(false)", HTML)
        self.assertIn("pageScroll:false", HTML)


if __name__ == "__main__":
    unittest.main()
