from pathlib import Path
import re
import unittest

HTML = Path("index.html").read_text(encoding="utf-8")
SCANNER = Path("scanner.py").read_text(encoding="utf-8")


class Task059StrategiesMenuChartTests(unittest.TestCase):
    def test_strategies_tab_and_four_menu_choices_are_english_and_timeframed(self):
        self.assertIn("['strategies','Strategies','Strategies'", HTML)
        self.assertIn('id="strategyChoicePanel" class="strategy-choice-panel"', HTML)
        self.assertNotIn('id="strategyChoicePanel" class="strategy-choice-panel" hidden', HTML)
        self.assertIn("strategyMenu.hidden=key!=='strategies'", HTML)
        self.assertIn("strategyMenu.hidden=false", HTML)
        self.assertIn('<strong>Medium-term</strong>', HTML)
        self.assertIn('<strong>Swing</strong>', HTML)
        self.assertIn('<strong>Scalping</strong>', HTML)
        self.assertIn('<strong>Intraday</strong><span>Готується</span>', HTML)
        self.assertIn('class="strategy-choice planned"', HTML)
        self.assertIn("strategyMenuReveal", HTML)
        self.assertIn("prefers-reduced-motion:reduce", HTML)

    def test_strategy_selection_applies_its_default_chart_interval(self):
        self.assertIn("function setStrategyChartInterval(strategyId)", HTML)
        self.assertIn("classic_4h:'4h',swing:'1d',scalping:'30m'", HTML)
        self.assertIn("state.activeStrategyId=selected.id;setStrategyChartInterval(selected.id)", HTML)
        self.assertIn("state.strategyCatalog=catalog;state.activeStrategyId=active.id;setStrategyChartInterval(active.id)", HTML)
        self.assertIn("control.value=interval", HTML)
        self.assertIn("localStorage.setItem('csp_chart_interval',interval)", HTML)
        self.assertIn("syncBinanceIntervalButtons()", HTML)

    def test_strategy_chart_titles_use_english_names_and_timeframes(self):
        self.assertIn("coin+'/USDT · Medium-term · '+interval+' · '+candles.length+' candles'", HTML)
        self.assertIn("coin+'/USDT · Swing · '+interval+' · '+candles.length+' candles'", HTML)
        self.assertIn("coin+'/USDT · Scalping · '+interval+' · '+candles.length+' candles'", HTML)
        self.assertIn("interval '+interval", HTML)

    def test_long_exit_and_historical_hold_markers_have_prices(self):
        self.assertIn("LONG:{position:'belowBar',color:'#35d49a',shape:'arrowUp'}", HTML)
        self.assertIn("EXIT:{position:'aboveBar',color:'#ff647c',shape:'arrowDown'}", HTML)
        self.assertIn("HOLD:{position:'aboveBar',color:'#f6c65b',shape:'arrowDown'}", HTML)
        self.assertIn("const normalizedEvents=eventRows.map(event=>", HTML)
        self.assertNotIn("let positionOpen=false,entryPrice=null,eventCursor=0", HTML)
        self.assertNotIn("if(positionOpen&&!changedOnCandle", HTML)
        self.assertIn("if(String(item.status||'').toUpperCase()==='HOLD')", HTML)
        self.assertEqual(HTML[HTML.index("function buildStrategySignalMarkers"):HTML.index("function applyChartMarkers")].count("addMarker('HOLD'"), 1)
        self.assertIn("size:1", HTML)
        self.assertIn("function showChartSignalDetails(time)", HTML)
        self.assertNotIn("text:side+' · '+fmtPrice(price,coin)", HTML)
        self.assertIn("return markers.sort((a,b)=>a.time-b.time||(a.position===b.position?0:a.position==='belowBar'?-1:1))", HTML)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_selected_strategy_remains_the_only_history_source(self):
        self.assertIn("state.activeStrategyId==='classic_4h'?state.strategyA:state.activeStrategyId==='swing'?state.swing:state.activeStrategyId==='scalping'?state.scalping:null", HTML)
        self.assertIn("const item=source?.states?.[coin]", HTML)
        self.assertEqual(HTML.count("state.chartSignalMarkers=buildStrategySignalMarkers(coin,candles,interval)"), 3)
        self.assertIn("state.candleSeries.setMarkers(showSignals&&timeframeMatches?(state.chartSignalMarkers||[]):[])", HTML)
        self.assertIn("showSignals=toggle?toggle.getAttribute('aria-pressed')==='true':true", HTML)

    def test_binance_chart_step_one_layout_is_preserved(self):
        self.assertIn("function setBinanceCandleRange(chart,el,candles,minBars=48,maxBars=360)", HTML)
        self.assertIn("rightBars=Math.max(6,Math.round(totalBars*.35))", HTML)
        self.assertIn("minBarSpacing:6,maxBarSpacing:12", HTML)
        self.assertIn("to:lastIndex+rightBars", HTML)
        self.assertIn("minBarSpacing:6,maxBarSpacing:12", HTML)
        self.assertIn("const aligned=(vals)=>vals.map((value,i)=>value==null?null:{time:times[i],value})", HTML)

    def test_server_signal_history_contract_is_read_only(self):
        self.assertIn('result.get("signal_history", [])', SCANNER)
        self.assertIn('"strategyA":{"calculated_at"', SCANNER)
        self.assertIn('"swing":{"calculated_at"', SCANNER)
        self.assertIn('"scalping":{"calculated_at"', SCANNER)

    def test_exactly_one_inline_script_and_existing_chart_intervals_remain(self):
        tags = re.findall(r'<script[^>]*>', HTML, re.I)
        inline = [tag for tag in tags if not re.search(r'\bsrc=', tag, re.I)]
        self.assertEqual(len(inline), 1)
        for interval in ("5m", "15m", "30m", "1h", "2h", "4h", "1d", "1w"):
            self.assertIn(f'data-chart-interval="{interval}"', HTML)


if __name__ == "__main__":
    unittest.main()
