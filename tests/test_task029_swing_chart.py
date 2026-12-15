import re
import unittest
from pathlib import Path


HTML = Path("index.html").read_text(encoding="utf-8")


class SwingChartContractTests(unittest.TestCase):
    def test_swing_chart_is_daily_and_uses_selected_coin(self):
        self.assertIn("loadSwingCandlestickChart()", HTML)
        self.assertIn("interval=1d&limit=500", HTML)
        self.assertIn("coin=state.selected", HTML)
        self.assertIn("Графік '+coin+'/USDT · 1D · Swing", HTML)

    def test_donchian_lines_are_visual_only_and_exclude_current_bar(self):
        self.assertIn("candles.slice(i-55,i)", HTML)
        self.assertIn("candles.slice(i-20,i)", HTML)
        self.assertIn("state.chartSeries.swingDonchianHigh", HTML)
        self.assertIn("state.chartSeries.swingDonchianLow", HTML)
        self.assertIn("state.chartSeries.swingSma200", HTML)
        self.assertNotIn("calculate_swing_state", HTML)

    def test_swing_chart_colors_and_visible_tradingview_logo(self):
        self.assertIn("color:'#05070c'", HTML)
        self.assertIn("addLine(upper,'#32e0a1',2)", HTML)
        self.assertIn("addLine(lower,'#ff647f',2)", HTML)
        self.assertIn("addLine(average,'#aab3c0',2)", HTML)
        style = HTML.split("</style>", 1)[0]
        self.assertIn('#priceChart a[href*="tradingview.com"]', style)
        self.assertIn("transform:scale(.6)", style)

    def test_swing_hides_classic_chart_controls_and_indicators(self):
        self.assertIn("body.swing-chart-mode #chartInterval", HTML)
        self.assertIn("body.swing-chart-mode #rsiPanel", HTML)
        self.assertIn("body.swing-chart-mode .indicator-controls", HTML)
        self.assertIn("state.activeStrategyId==='swing'", HTML)
        self.assertIn("loadSwingCandlestickChart();return", HTML)

    def test_one_inline_script_and_one_empty_external_script(self):
        scripts = re.findall(r"<script\b([^>]*)>([\s\S]*?)</script>", HTML, re.IGNORECASE)
        inline = [(attrs, body) for attrs, body in scripts if not re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        external = [(attrs, body) for attrs, body in scripts if re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1)
        self.assertEqual(len(external), 1)
        self.assertEqual(external[0][1].strip(), "")


if __name__ == "__main__":
    unittest.main()
