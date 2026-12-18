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
        self.assertIn("new URLSearchParams({symbol:binanceSpotSymbolForCoin(coin),interval,limit:'1000',startTime:String(startMs),endTime:String(endMs)})", HTML)
        self.assertIn("beforeOpenMs-1", HTML)
        self.assertIn("async function fetchOlderBinanceChartHistory", HTML)
        self.assertIn("csp_chart_interval", HTML)

    def test_exactly_one_inline_script_and_empty_external_script(self):
        self.assertEqual(HTML.count("<script"), 2)
        self.assertEqual(HTML.count("<script>"), 1)
        self.assertIn('crossorigin="anonymous"></script>', HTML)



if __name__ == "__main__":
    unittest.main()
