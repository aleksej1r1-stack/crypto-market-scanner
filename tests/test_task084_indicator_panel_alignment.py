from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def function_body(name):
    start = HTML.index(f"function {name}(")
    opening = HTML.index("{", start)
    depth = 0
    quote = None
    escaped = False
    for index in range(opening, len(HTML)):
        char = HTML[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ("'", '"') or char == chr(96):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return HTML[start:index + 1]
    raise AssertionError(f"Unclosed JavaScript function: {name}")


class Task084IndicatorPanelAlignmentTests(unittest.TestCase):
    def test_all_charts_start_without_duplicate_time_axes_and_use_compact_axis_labels(self):
        options = function_body("chartOptions")
        self.assertIn("visible:false,ticksVisible:false,borderVisible:false", options)
        self.assertIn("minimumWidth:1", options)
        self.assertIn("tickMarkFormatter:formatPragueAxisTime", options)
        self.assertIn("crosshair:{mode:1,horzLine:{visible:false}}", options)
        axis_formatter = function_body("formatPragueAxisTime")
        self.assertIn("day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'", axis_formatter)
        self.assertIn("replace(',','')", axis_formatter)

    def test_only_the_last_visible_indicator_panel_owns_the_single_time_axis(self):
        sync = function_body("syncSharedTimeAxisVisibility")
        for panel in ("rsiPanel", "macdPanel", "adxPanel", "kdjPanel", "obvPanel", "stochrsiPanel", "cciPanel"):
            self.assertIn(panel, sync)
        self.assertIn("if(panel&&chart&&!panel.hidden)axisChart=chart", sync)
        self.assertIn("visible,ticksVisible:visible,borderVisible:visible", sync)
        self.assertIn("state.priceChart", sync)

    def test_every_indicator_plot_reserves_the_main_price_axis_width(self):
        sync = function_body("syncIndicatorPriceScaleWidths")
        self.assertIn("price.priceScale('right').width()", sync)
        self.assertIn("minimumWidth:width,ticksVisible:false,borderVisible:false", sync)
        self.assertIn("state.chartTimeScaleCharts", sync)
        resize = function_body("resizeChartPanels")
        self.assertIn("syncIndicatorPriceScaleWidths()", resize)
        self.assertIn("syncSharedTimeAxisVisibility()", resize)

    def test_every_indicator_chart_has_all_candle_times_even_during_calculation_warmup(self):
        anchor = function_body("addChartTimeAnchor")
        self.assertIn("times.map(time=>({time,value:0}))", anchor)
        self.assertIn("lineVisible:false", anchor)
        self.assertIn("chartAnchorSignature(times)", anchor)
        self.assertIn("state.chartAnchorSignature===signature", function_body("refreshChartTimeAnchors"))
        refresh = function_body("refreshChartTimeAnchors")
        self.assertIn("state.chartTimeAnchors.values()", refresh)
        self.assertIn("refreshChartTimeAnchors(times)", function_body("updateChartSeriesForHistory"))
        self.assertIn("refreshChartTimeAnchors(candles.map(c=>c.time))", function_body("refreshLiveChartIndicators"))
        self.assertIn("addChartTimeAnchor(rsiChart,times)", function_body("addStrategyIndicatorPanels"))
        self.assertIn("addChartTimeAnchor(macdChart,times)", function_body("addStrategyIndicatorPanels"))
        self.assertIn("addChartTimeAnchor(chart,times)", function_body("renderExtraChart"))
        self.assertIn("addChartTimeAnchor(rc,times);addChartTimeAnchor(mc,times);addChartTimeAnchor(ac,times)", HTML)

    def test_logical_range_and_crosshair_are_synchronized_for_every_registered_chart(self):
        sync = function_body("syncChartTimeScales")
        crosshair = function_body("syncChartCrosshairs")
        self.assertIn("setVisibleLogicalRange(range)", sync)
        self.assertIn("syncChartCrosshairs(known)", sync)
        self.assertIn("subscribeCrosshairMove", crosshair)
        self.assertIn("setCrosshairPosition(value,series,param.time)", crosshair)
        self.assertIn("clearCrosshairPosition()", crosshair)

    def test_crosshair_uses_each_panel_series_at_the_same_candle_time(self):
        series = function_body("chartCrosshairSeries")
        for name in ("state.candleSeries", "state.chartSeries.rsi", "state.chartSeries.macdHist", "state.chartSeries.adx", "state.extraIndicatorSeriesByType"):
            self.assertIn(name, series)
        value = function_body("chartCrosshairValue")
        self.assertIn("state.chartTimeAnchors?.get(chart)", series)
        self.assertIn("item.time", value)
        self.assertIn("point.close??point.open", value)

    def test_extra_panels_join_shared_axis_range_width_and_crosshair_sync(self):
        render = function_body("renderExtraChart")
        self.assertIn("syncChartTimeScales([state.priceChart,chart])", render)
        self.assertIn("syncIndicatorPriceScaleWidths()", render)
        self.assertIn("syncSharedTimeAxisVisibility()", render)
        self.assertIn("syncExtraChartToPrice(type)", render)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_every_lower_panel_is_included_and_existing_independent_controls_remain(self):
        visibility = function_body("syncLowerIndicatorPanelVisibility")
        for name in ("macd", "rsi", "kdj", "obv", "stochrsi", "cci"):
            self.assertIn(name, visibility)
        self.assertIn("renderExtraChart(type)", visibility)
        self.assertIn("syncSharedTimeAxisVisibility()", visibility)
        self.assertIn("selectChartPanel", HTML)

    def test_one_inline_application_script_and_no_workflow_changes_are_expected(self):
        tags = [part.split(">", 1)[0] for part in HTML.lower().split("<script")[1:]]
        self.assertEqual(sum("src=" not in tag for tag in tags), 1)
        self.assertIn("function buildStrategySignalMarkers", HTML)
        self.assertIn("function strategySignalTimeframeMatches", HTML)


if __name__ == "__main__":
    unittest.main()
