from pathlib import Path
import re
import unittest

HTML = Path("index.html").read_text(encoding="utf-8")


class Task057BinanceChartStepOneTests(unittest.TestCase):
    def test_latest_candles_use_a_right_hand_price_space(self):
        self.assertIn("function setBinanceCandleRange(chart,el,candles,minBars=48,maxBars=360)", HTML)
        self.assertIn("rightBars=Math.max(6,Math.round(totalBars*.35))", HTML)
        self.assertIn("minBarSpacing:6,maxBarSpacing:12", HTML)
        self.assertIn("candleBars=Math.max(1,totalBars-rightBars)", HTML)
        self.assertIn("to:lastIndex+rightBars", HTML)
        self.assertIn("minBarSpacing:6,maxBarSpacing:12", HTML)

    def test_all_three_chart_modes_use_the_shared_binance_range(self):
        self.assertIn("setBinanceCandleRange(chart,el,candles,48,360)", HTML)
        self.assertIn("fitPriceChart(pc,el,candles,50,360)", HTML)
        self.assertIn("fitPriceChart(pc,el,candles,48,360)", HTML)
        self.assertNotIn("to:lastIndex});", HTML)

    def test_indicator_and_ma_lines_do_not_project_beyond_the_last_candle(self):
        self.assertIn("const aligned=(vals)=>vals.map((value,i)=>value==null?null:{time:times[i],value})", HTML)
        self.assertNotIn("const shifted=(vals)", HTML)
        self.assertNotIn("times[times.length-1]+", HTML)
        self.assertIn("Number(row[0])<=lastCandleTime", HTML)

    def test_swing_and_scalping_strategy_price_lines_are_removed(self):
        self.assertNotIn("addLevel(item?.signal_price", HTML)
        self.assertNotIn("addLevel(swingState?.signal_price", HTML)
        self.assertNotIn("const item=state.scalping?.states?.[coin],addLevel=", HTML)
        self.assertNotIn("const swingState=state.swing?.states?.[coin],addLevel=", HTML)
        self.assertIn("state.chartSeries.swingDonchianHigh=addLine(upper", HTML)
        self.assertIn("state.chartSeries.scalpingDonchianHigh=addLine(upper", HTML)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_indicator_visibility_remains_controlled_by_toggles(self):
        self.assertIn("show('swingDonchianHigh',enabled.donchianHigh)", HTML)
        self.assertIn("show('scalpingDonchianHigh',enabled.donchianHigh)", HTML)
        self.assertIn("['volume','ma20','ma50','ma100','ma200','ema20','ema50','vwap'].forEach(k=>show(k,enabled[k]))", HTML)
        self.assertIn("syncIndicatorVisibility(false)", HTML)

    def test_one_inline_script_and_supported_intervals_remain(self):
        script_tags = re.findall(r'<script[^>]*>', HTML, re.I)
        inline = [tag for tag in script_tags if not re.search('src=', tag, re.I)]
        self.assertEqual(len(inline), 1)
        for interval in ("5m", "15m", "30m", "1h", "2h", "4h", "1d", "1w"):
            self.assertIn(f'data-chart-interval="{interval}"', HTML)


if __name__ == "__main__":
    unittest.main()
