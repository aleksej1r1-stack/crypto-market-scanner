from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class Task086ChartSettingsTests(unittest.TestCase):
    def test_settings_panel_has_requested_chart_controls(self):
        for control in (
            "chartSettingType", "chartSettingUp", "chartSettingDown",
            "chartSettingGrid", "chartSettingPriceScale", "chartSettingTimeScale",
            "chartSettingSpacing", "chartSettingVisible", "chartSettingLastRight",
            "chartSettingsReset", "chartSettingsClose",
        ):
            with self.subTest(control=control):
                self.assertIn(f'id="{control}"', HTML)

    def test_indicator_settings_include_period_color_width_and_toggle(self):
        self.assertIn("input.dataset.settingField=field", HTML)
        self.assertIn("['enabled','Вкл.','checkbox'", HTML)
        self.assertIn("['period','Період','number'", HTML)
        self.assertIn("['color','Колір','color'", HTML)
        self.assertIn("['width','Товщина','number'", HTML)
        self.assertIn("chartIndicatorSettings", HTML)

    def test_rsi_and_macd_parameters_are_wired_to_calculation(self):
        for control in ("chartSettingRsiLow", "chartSettingRsiHigh",
                        "chartSettingMacdFast", "chartSettingMacdSlow",
                        "chartSettingMacdSignal"):
            self.assertIn(f'id="{control}"', HTML)
        self.assertIn("rsiValues(closes,chartSettings.indicators.rsi.period||14)", HTML)
        self.assertIn("ema(closes,chartSettings.macdFast)", HTML)
        self.assertIn("ema(valid,chartSettings.macdSignal)", HTML)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_settings_are_saved_per_device_and_reset(self):
        self.assertIn("csp_chart_settings_v1", HTML)
        self.assertIn("localStorage.setItem('csp_chart_settings_v1'", HTML)
        self.assertIn("chartSettings=cloneChartSettings(CHART_SETTINGS_DEFAULTS)", HTML)

    def test_chart_type_and_viewport_are_applied_without_reloading_candles(self):
        self.assertIn("line.__chartLineMode=true", HTML)
        self.assertIn("chart.removeSeries(state.candleSeries)", HTML)
        self.assertIn("chart.timeScale().setVisibleLogicalRange(range)", HTML)
        self.assertIn("chartSettings.visible+1", HTML)

    def test_strategy_signal_timeframe_guard_is_unchanged(self):
        self.assertIn("if(!strategySignalTimeframeMatches(state.activeStrategyId,interval))return [];", HTML)
        self.assertIn("classic_4h:'4h',swing:'1d',scalping:'30m'", HTML)


    def test_existing_strategy_indicator_defaults_are_preserved_before_customization(self):
        self.assertIn("chartSettingsHasSaved", HTML)
        self.assertIn("syncChartSettingsToggles(chartSettingsHasSaved)", HTML)
        self.assertIn("function syncChartSettingsToggles(useSaved=chartSettingsHasSaved)", HTML)
        self.assertIn("else{const source=b||pb;if(source)c.enabled=source.getAttribute('aria-pressed')==='true'}", HTML)

    def test_line_chart_live_updates_use_line_series_value_shape(self):
        self.assertIn("if(state.candleSeries.__chartLineMode)state.candleSeries.update({time:candle.time,value:candle.close})", HTML)
        self.assertIn("if(state.candleSeries?.__chartLineMode)state.candleSeries.update({time,value:candle.close})", HTML)

    def test_exactly_one_inline_application_script(self):
        inline = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", HTML, flags=re.I)
        self.assertEqual(len(inline), 1)
        self.assertEqual(HTML.count("</script>"), 2)  # one external and one inline


if __name__ == "__main__":
    unittest.main()
