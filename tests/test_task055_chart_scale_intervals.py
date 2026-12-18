from pathlib import Path
import re
import unittest

HTML = Path("index.html").read_text(encoding="utf-8")


class Task055ChartScaleIntervalsTests(unittest.TestCase):
    def test_requested_visible_intervals_are_available(self):
        for interval in ("5m", "15m", "30m", "1h", "2h", "4h", "1d", "1w"):
            self.assertIn(f'data-chart-interval="{interval}"', HTML)

    def test_chart_autoscale_and_right_candle_space_are_shared(self):
        self.assertIn("function fitPriceChart(chart,el,candles,minBars=48,maxBars=360)", HTML)
        self.assertIn("autoScale:true,scaleMargins:{top:.05,bottom:.07}", HTML)
        self.assertIn("Math.floor(width/8)", HTML)
        self.assertIn("minBarSpacing:6,maxBarSpacing:12", HTML)
        self.assertIn("totalBars*.35", HTML)
        self.assertIn("autoscaleInfoProvider:()=>null", HTML)
        self.assertIn("to:lastIndex+rightBars", HTML)
        self.assertIn("container.scrollLeft=Math.max(0,left-(container.clientWidth-active.offsetWidth)/2)", HTML)

    def test_all_strategy_charts_bind_full_candle_details(self):
        self.assertIn("function setCandleMetaFromKlines(raw)", HTML)
        self.assertIn("function bindCandleInfoToChart(chart)", HTML)
        self.assertGreaterEqual(HTML.count("bindCandleInfoToChart(pc)"), 2)
        self.assertIn("takerBuyVolume:+k[9]", HTML)
        self.assertIn("showCandleInfo(candle)", HTML)

    def test_scalping_markers_are_not_overwritten_after_strategy_markers(self):
        scalp = HTML[HTML.index("async function loadScalpingCandlestickChart"):HTML.index("async function loadSwingCandlestickChart")]
        self.assertIn("state.chartSignalMarkers=buildStrategySignalMarkers(coin,candles,interval);applyChartMarkers()", scalp)
        self.assertNotIn("cs.setMarkers([{time:Number(item.signal_marker.time)", scalp)

    def test_empty_signal_groups_are_hidden(self):
        self.assertGreaterEqual(HTML.count("group.hidden=!items.length"), 3)
        self.assertIn(".strategy-a-group[hidden],.strategy-a-empty{display:none!important}", HTML)

    def test_exactly_one_inline_script_and_external_library_remain(self):
        scripts = re.findall(r"<script\b([^>]*)>([\s\S]*?)</script>", HTML, re.I)
        inline = [body for attrs, body in scripts if not re.search(r"\bsrc\s*=", attrs)]
        external = [body for attrs, body in scripts if re.search(r"\bsrc\s*=", attrs)]
        self.assertEqual(len(inline), 1)
        self.assertTrue(inline[0].strip())
        self.assertTrue(external)
        self.assertIn('crossorigin="anonymous"></script>', HTML)


if __name__ == "__main__":
    unittest.main()
