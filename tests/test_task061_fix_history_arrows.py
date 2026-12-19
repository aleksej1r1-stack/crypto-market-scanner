from pathlib import Path
import re
import unittest


HTML = Path("index.html").read_text(encoding="utf-8")


def function_body(source, name, next_name):
    start = source.index(f"function {name}(")
    end = source.index(f"function {next_name}(", start)
    return source[start:end]


class Task061HistoryArrowsTests(unittest.TestCase):
    def test_open_position_has_exactly_one_hold_marker(self):
        body = function_body(HTML, "buildStrategySignalMarkers", "applyChartMarkers")
        self.assertEqual(body.count("addMarker('HOLD'"), 1)
        self.assertIn("String(item.status||'').toUpperCase()==='HOLD'", body)
        self.assertIn("item.last_closed_at||source?.last_closed_at||candles[candles.length-1].time", body)
        self.assertNotIn("for(let candleIndex=0;candleIndex<candles.length;candleIndex++)", body)
        self.assertNotIn("positionOpen&&!changedOnCandle", body)

    def test_long_and_exit_history_events_are_kept_and_deduplicated(self):
        body = function_body(HTML, "buildStrategySignalMarkers", "applyChartMarkers")
        self.assertIn("Array.isArray(item.signal_history)", body)
        self.assertIn("['LONG','EXIT'].includes(side)", body)
        self.assertIn("const key=side+':'+time;if(seen.has(key))return;seen.add(key)", body)
        self.assertIn("for(const event of normalizedEvents)addMarker(event.side,event.stamp,event.price)", body)

    def test_older_binance_pages_are_bounded_and_do_not_overlap(self):
        body = function_body(HTML, "fetchOlderBinanceChartHistory", "appendChartHistoryRange")
        self.assertIn("pageSize=1000", body)
        self.assertIn("limit:String(pageSize)", body)
        self.assertIn("beforeOpenMs-pageSize*intervalMs", body)
        self.assertIn("endTime:String(endMs)", body)
        self.assertIn("Number(row[0])<beforeOpenMs", body)
        self.assertIn("Number(row[0])>=historyStartMs", body)
        self.assertIn("return [...unique.values()].sort", body)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_history_is_loaded_for_all_three_strategy_charts_and_actual_range_is_shown(self):
        self.assertEqual(HTML.count("fetchBinanceChartHistory(coin,interval,request,earliestStrategySignalTimeMs(coin,interval))"), 3)
        self.assertEqual(HTML.count("appendChartHistoryRange(candles)"), 4)
        self.assertIn("function appendChartHistoryRange(candles)", HTML)
        self.assertIn("candles[0].time", HTML)
        self.assertIn("candles[candles.length-1].time", HTML)

    def test_ma_readout_css_and_dom_references_are_really_removed(self):
        for stale in ("chartMaPanel", "chartMaValues", "chartMaCross", "updateChartMABox"):
            self.assertNotIn(stale, HTML)
        for period in (20, 50, 100, 200):
            self.assertIn(f'data-indicator="ma{period}"', HTML)
        self.assertNotIn("updateLastClosedCandleLabel", HTML)
        self.assertNotIn("lastClosedCandle", HTML)

    def test_candle_width_is_responsive_and_no_longer_capped_at_110_bars(self):
        self.assertIn("function setBinanceCandleRange(chart,el,candles,minBars=48,maxBars=360)", HTML)
        self.assertIn("Math.min(72,maxBars,Math.floor(width/8))", HTML)
        self.assertIn("maxBarSpacing:12", HTML)
        self.assertIn("rightBars=Math.max(6,Math.round(totalBars*.35))", HTML)
        self.assertIn("to:lastIndex+rightBars", HTML)
        self.assertIn("fitPriceChart(chart,el,candles,minBars=48,maxBars=360)", HTML)
        self.assertIn("fitPriceChart(pc,el,candles,50,360)", HTML)
        self.assertIn("fitPriceChart(pc,el,candles,48,360)", HTML)

    def test_exactly_one_inline_script_and_strategy_controls_remain(self):
        tags = re.findall(r'<script\b([^>]*)>', HTML, re.I)
        self.assertEqual(sum(not re.search(r'\bsrc=', tag, re.I) for tag in tags), 1)
        self.assertIn('data-indicator="strategySignals"', HTML)
        self.assertIn('data-indicator="ma20"', HTML)
        self.assertIn('data-indicator="ma200"', HTML)
        self.assertIn('data-chart-interval="1d"', HTML)


if __name__ == "__main__":
    unittest.main()
