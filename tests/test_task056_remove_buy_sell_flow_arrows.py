from pathlib import Path
import re
import unittest

HTML = Path("index.html").read_text(encoding="utf-8")


class Task056FlowArrowsAndChartWidthTests(unittest.TestCase):
    def test_buy_sell_percentage_flow_markers_are_removed(self):
        self.assertNotIn("function orderFlowMarkers", HTML)
        self.assertNotIn("function updateOrderFlowMarkers", HTML)
        self.assertNotIn("updateOrderFlowMarkers()", HTML)
        self.assertNotIn("orderFlowMarkers(raw)", HTML)
        self.assertNotIn("BUY '+Math.round", HTML)
        self.assertNotIn("SELL '+Math.round", HTML)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_only_strategy_signal_markers_are_applied(self):
        self.assertIn("state.candleSeries.setMarkers(showSignals&&timeframeMatches?(state.chartSignalMarkers||[]):[])", HTML)
        self.assertIn("LONG:{position:'belowBar',color:'#35d49a',shape:'arrowUp'}", HTML)
        self.assertIn("EXIT:{position:'aboveBar',color:'#ff647c',shape:'arrowDown'}", HTML)
        self.assertIn("HOLD:{position:'aboveBar',color:'#f6c65b',shape:'arrowDown'}", HTML)
        self.assertIn("size:1", HTML)
        self.assertIn("function showChartSignalDetails(time)", HTML)
        self.assertNotIn("text:side+' · '+fmtPrice(price,coin)", HTML)
        self.assertIn("addMarker('HOLD'", HTML)

    def test_strategy_markers_use_price_and_deduplicate_per_candle(self):
        self.assertIn("const price=Number(priceValue)>0?Number(priceValue):Number(candle.close)", HTML)
        self.assertIn("const key=side+':'+time;if(seen.has(key))return;seen.add(key)", HTML)

    def test_full_width_responsive_chart_and_shared_autoscale(self):
        self.assertIn(".chart-layout{grid-template-columns:minmax(0,1fr)!important}", HTML)
        self.assertIn(".chart-primary,.chart-primary .chartbox,.chart-primary .price-chart{width:100%;min-width:0;max-width:100%}", HTML)
        self.assertIn("chart.timeScale().setVisibleLogicalRange({from:Math.max(0,lastIndex-candleBars+1),to:lastIndex+rightBars})", HTML)
        self.assertIn("rightPriceScale:{visible:true,autoScale:true,scaleMargins:{top:.05,bottom:.07}}", HTML)
        self.assertIn("timeScale().applyOptions({minBarSpacing:6,maxBarSpacing:12,lockVisibleTimeRangeOnResize:true})", HTML)

    def test_all_requested_intervals_are_still_available(self):
        for interval in ("5m", "15m", "30m", "1h", "2h", "4h", "1d", "1w"):
            self.assertIn(f'data-chart-interval="{interval}"', HTML)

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
