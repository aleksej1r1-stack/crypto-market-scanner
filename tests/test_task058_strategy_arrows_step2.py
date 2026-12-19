from pathlib import Path
import re
import unittest

HTML = Path("index.html").read_text(encoding="utf-8")
SCANNER = Path("scanner.py").read_text(encoding="utf-8")


class Task058StrategyArrowsStepTwoTests(unittest.TestCase):
    def test_selected_strategy_is_the_only_marker_source(self):
        self.assertIn("state.activeStrategyId==='classic_4h'?state.strategyA:state.activeStrategyId==='swing'?state.swing:state.activeStrategyId==='scalping'?state.scalping:null", HTML)
        self.assertIn("const item=source?.states?.[coin]", HTML)
        self.assertNotIn("orderFlowMarkers", HTML)
        self.assertNotIn("BUY '+Math.round", HTML)
        self.assertNotIn("SELL '+Math.round", HTML)

    def test_long_exit_and_hold_have_distinct_price_labelled_arrows(self):
        self.assertIn("LONG:{position:'belowBar',color:'#35d49a',shape:'arrowUp'}", HTML)
        self.assertIn("EXIT:{position:'aboveBar',color:'#ff647c',shape:'arrowDown'}", HTML)
        self.assertIn("HOLD:{position:'aboveBar',color:'#f6c65b',shape:'arrowDown'}", HTML)
        self.assertIn("size:1", HTML)
        self.assertIn("function showChartSignalDetails(time)", HTML)
        self.assertNotIn("text:side+' · '+fmtPrice(price,coin)", HTML)
        self.assertIn("addMarker('HOLD'", HTML)

    def test_every_available_historical_event_is_mapped_to_its_actual_chart_candle(self):
        self.assertIn("const eventRows=Array.isArray(item.signal_history)?item.signal_history:[]", HTML)
        self.assertIn("for(const event of normalizedEvents)addMarker(event.side,event.stamp,event.price)", HTML)
        self.assertIn("const candleTimeAt=stamp=>", HTML)
        self.assertIn("if(candles[middle].time<=stamp)low=middle+1;else high=middle", HTML)
        self.assertNotIn("Math.floor(stamp/step)*step", HTML)
        self.assertIn("return markers.sort((a,b)=>a.time-b.time||(a.position===b.position?0:a.position==='belowBar'?-1:1))", HTML)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_all_three_active_chart_modes_render_the_selected_strategy_history(self):
        self.assertEqual(HTML.count("state.chartSignalMarkers=buildStrategySignalMarkers(coin,candles,interval)"), 3)
        self.assertIn("state.candleSeries.setMarkers(showSignals&&timeframeMatches?(state.chartSignalMarkers||[]):[])", HTML)
        self.assertIn("showSignals=toggle?toggle.getAttribute('aria-pressed')==='true':true", HTML)

    def test_server_publishes_historical_events_for_each_strategy(self):
        self.assertIn('result.get("signal_history", [])', SCANNER)
        self.assertIn('"strategyA":{"calculated_at"', SCANNER)
        self.assertIn('"swing":{"calculated_at"', SCANNER)
        self.assertIn('"scalping":{"calculated_at"', SCANNER)
        self.assertIn('"states":strategy_a_by_symbol', SCANNER)
        self.assertIn('"states":swing_by_symbol', SCANNER)
        self.assertIn('"states":scalping_by_symbol', SCANNER)

    def test_binance_step_one_layout_is_preserved(self):
        self.assertIn("function setBinanceCandleRange(chart,el,candles,minBars=48,maxBars=360)", HTML)
        self.assertIn("to:lastIndex+rightBars", HTML)
        self.assertIn("minBarSpacing:6,maxBarSpacing:12", HTML)
        self.assertIn("const aligned=(vals)=>vals.map((value,i)=>value==null?null:{time:times[i],value})", HTML)

    def test_exactly_one_inline_script_and_supported_intervals_remain(self):
        tags = re.findall(r'<script[^>]*>', HTML, re.I)
        inline = [tag for tag in tags if not re.search('src=', tag, re.I)]
        self.assertEqual(len(inline), 1)
        for interval in ("5m", "15m", "30m", "1h", "2h", "4h", "1d", "1w"):
            self.assertIn(f'data-chart-interval="{interval}"', HTML)


if __name__ == "__main__":
    unittest.main()
