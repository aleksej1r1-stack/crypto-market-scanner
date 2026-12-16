import re
import unittest
from pathlib import Path

HTML = Path("index.html").read_text(encoding="utf-8")


class Task041ChartScaleTests(unittest.TestCase):
    def test_sma200_is_excluded_from_price_autoscale(self):
        self.assertIn("autoscaleInfoProvider:()=>null", HTML)
        self.assertIn("state.chartSeries.swingSma200=smaLine", HTML)
        self.assertIn("state.chartSeries.scalpingSma200=smaLine", HTML)
        self.assertIn("state.chartSeries.dailySma200=dailySmaSeries", HTML)

    def test_distant_sma200_is_filtered_and_reported_in_subtitle(self):
        self.assertIn("function chartSma200Range(candles,visibleBars,latestValue)", HTML)
        self.assertIn("average[i]<smaRange.low||average[i]>smaRange.high", HTML)
        self.assertIn("dailyValues[i]<smaRange.low||dailyValues[i]>smaRange.high", HTML)
        self.assertIn("SMA200: '+fmtPrice(range.latest,coin)+', ціна '+range.position", HTML)

    def test_volume_uses_independent_bottom_scale(self):
        self.assertIn("priceScaleId:'volume'", HTML)
        self.assertIn("scaleMargins:{top:.82,bottom:0}", HTML)
        self.assertIn("scaleMargins:{top:.08,bottom:.20}", HTML)

    def test_selected_interval_control_and_requested_hour_options_remain(self):
        self.assertIn("state.chartInterval||'4h'", HTML)
        for interval in ("'1h'", "'4h'", "'12h'", "'1d'"):
            self.assertIn(interval, HTML)
        self.assertIn("encodeURIComponent(interval)", HTML)
        self.assertIn("csp_chart_interval", HTML)

    def test_exactly_one_inline_script_and_empty_external_script(self):
        scripts = re.findall(r"<script\\b([^>]*)>([\\s\\S]*?)</script>", HTML, re.IGNORECASE)
        inline = [(attrs, body) for attrs, body in scripts if not re.search(r"\\bsrc\\s*=", attrs, re.IGNORECASE)]
        external = [(attrs, body) for attrs, body in scripts if re.search(r"\\bsrc\\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1)
        self.assertEqual(len(external), 1)
        self.assertEqual(external[0][1].strip(), "")


if __name__ == "__main__":
    unittest.main()
