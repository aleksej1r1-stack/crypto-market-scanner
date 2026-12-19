from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class TradeCanvasMirrorTests(unittest.TestCase):
    def test_tradecanvas_bundle_is_loaded_alongside_the_live_chart_engine(self):
        self.assertIn("new URL('dist/tradecanvas.bundle.js',document.baseURI).href", HTML)
        self.assertIn("script.src='https://cdn.jsdelivr.net/npm/lightweight-charts@4.2.2/dist/lightweight-charts.standalone.production.js'", HTML)
        self.assertIn('data-chart-engine="lightweight" hidden', HTML)
        self.assertIn("function ensureLightweightCharts()", HTML)
        self.assertRegex(HTML, r'<script src="https://cdn\.jsdelivr\.net/npm/lightweight-charts@4\.2\.2/dist/lightweight-charts\.standalone\.production\.js" integrity="sha384-[^"]+" crossorigin="anonymous">')
        self.assertIn('id="priceChart"', HTML)
        self.assertIn('id="tradeCanvasMirror"', HTML)

    def test_all_three_active_strategies_mount_the_same_binance_payload(self):
        self.assertIn("async function loadCandlestickChart()", HTML)
        self.assertIn("async function loadSwingCandlestickChart()", HTML)
        self.assertIn("async function loadScalpingCandlestickChart()", HTML)

    def test_tradecanvas_parity_checks_exact_ohlcv_and_prague_timezone(self):
        self.assertIn("chart.setTimeZone('Europe/Prague')", HTML)
        self.assertIn("const received=chart.getData(),zone=chart.getTimeZone()", HTML)
        self.assertIn("Number(actual.time)!==Number(row[0])", HTML)
        self.assertIn("Number(actual.volume||0)!==Number(row[5]||0)", HTML)
        for key in ("open", "high", "low", "close"):
            self.assertIn(key, HTML[HTML.index("function mountTradeCanvasMirror"):HTML.index("function syncTradeCanvasMirrorHistory")])
        self.assertIn("TradeCanvas parity mismatch", HTML)
        self.assertNotIn("tradeCanvasAudit", HTML)
        self.assertIn("applyTradeCanvasDefaultViewport(chart,host,request)", HTML)
        self.assertIn("chart.setVisibleRange(Number(first.time),Number(last.time))", HTML)
        self.assertIn("const count=Math.min(60,bars.length),first=bars[bars.length-count],last=bars[bars.length-1]", HTML)
        self.assertIn("chart.setAutoScale(true)", HTML)
        self.assertIn("rightMargin:2", HTML)
        self.assertIn("chart.setTimeFormatter((time,context)=>formatTradeCanvasAxisTime(time,context,interval))", HTML)
        self.assertIn("widget.setSettings({volumeVisible:true})", HTML)
        self.assertIn("const latestRaw=state.chartCoin===coin", HTML)
        self.assertIn("chart.on('barClick'", HTML)
        self.assertIn("async function loadTradeCanvasPrimary()", HTML)
        self.assertEqual(HTML.count("await mountTradeCanvasMirror(state.chartCoin,state.chartLoadedInterval||state.chartInterval,state.chartCandles,state.chartRaw,state.chartRequest)"), 1)

    def test_tradecanvas_signal_and_candle_taps_open_price_details(self):
        self.assertIn("chart.on('barClick'", HTML)
        self.assertIn("chart.on('signalMarkerClick'", HTML)
        self.assertIn("showChartSignalDetails(time)", HTML)
        self.assertIn("chart.setSignalMarkers(markers)", HTML)
        self.assertIn("time=Number(signal.time)*1000", HTML)
        self.assertIn("side==='LONG'?'long':side==='EXIT'?'short':side==='HOLD'?'neutral'", HTML)
        self.assertIn("strategySignalTimeframeMatches(state.activeStrategyId,interval)", HTML)
        self.assertIn("label:side+' '+fmtPrice(price,source)", HTML)

    def test_tradecanvas_primary_suppresses_legacy_indicator_panels(self):
        self.assertIn("document.body.classList.contains('tradecanvas-primary')", HTML)
        self.assertIn("panel.hidden=true;panel.style.setProperty('display','none','important')", HTML)
        self.assertIn("syncLowerIndicatorPanelVisibility();\n  syncTradeCanvasIndicators();", HTML)

    def test_six_indicators_stack_in_tradecanvas_and_use_native_controls(self):
        self.assertIn('function syncTradeCanvasIndicators()', HTML)
        self.assertIn('bundle.registerKDJ(chart)', HTML)
        self.assertIn("chart.addIndicator(type==='kdj'?'cspKdj':type,{},'bottom')", HTML)
        self.assertIn("function resizeTradeCanvasHost()", HTML)
        self.assertIn("const priceHeight=mobile?420:520", HTML)
        self.assertIn("const paneHeight=mobile?82:104", HTML)
        self.assertIn("function tradeCanvasShouldYieldPageScroll(){return window.matchMedia?.('(pointer: coarse)').matches===true;}", HTML)
        self.assertIn("chartOptions:{pageScroll,density:'comfortable'", HTML)
        self.assertIn("chart.setPageScroll(pageScroll)", HTML)
        self.assertNotIn("chart.setPageScroll(false)", HTML)
        self.assertNotIn("pageScroll:false", HTML)
        self.assertNotIn("chart.scrollBars(23)", HTML)
        self.assertNotIn("freePan:true", HTML)
        self.assertIn('chart.removeIndicator(current)', HTML)
        self.assertIn('syncIndicatorVisibility(true);syncTradeCanvasIndicators();', HTML)
        self.assertIn("locale:'uk-UA',messages:window.TradeCanvasBundle.uk", HTML)
        self.assertIn("toolbar.symbol", HTML)
        self.assertIn("toolbar.indicators", HTML)
        self.assertIn("indicatorLegend:false,statusBar:false,selectionToolbar:false", HTML)
        self.assertIn("const priceHeight=mobile?420:520", HTML)
        self.assertIn("const paneHeight=mobile?82:104", HTML)
        self.assertIn("arrowSize:7,showLabel:true", HTML)
        self.assertIn("Number(signal.candleClose??signal.price)", HTML)
        self.assertNotIn('tradeCanvasAudit', HTML)
        self.assertIn('body.tradecanvas-indicators-active #rsiPanel', HTML)

    def test_coin_tap_uses_strategy_timeframe_and_hides_tradecanvas_on_other_tabs(self):
        start = HTML.index("function selectCoin(s,focusChart=false)")
        end = HTML.index("function setCoinScreenTab(tab)", start)
        self.assertIn("if(focusChart)setStrategyChartInterval(state.activeStrategyId)", HTML[start:end])
        self.assertIn("'.chart-engine-comparison'", HTML)
        tab_start = HTML.index("function setCoinScreenTab(tab)")
        tab_end = HTML.index("function ", tab_start + 10)
        tab_logic = HTML[tab_start:tab_end]
        self.assertNotIn("'#chartSettingsPanel'", tab_logic)
        self.assertIn("settingsPanel.hidden=!isPrice||settingsToggle?.getAttribute('aria-expanded')!=='true'", tab_logic)

    def test_tradecanvas_mirror_tracks_live_and_backfilled_binance_bars(self):
        self.assertIn("mirror.updateLastBar(mirrorBar)", HTML)
        self.assertIn("mirror.appendBar(mirrorBar)", HTML)
        self.assertIn("syncTradeCanvasMirrorHistory(state.chartRaw)", HTML)
        self.assertIn("syncTradeCanvasMirrorHistory(merged)", HTML)

    def test_tradecanvas_scroll_and_signal_backfill_load_older_binance_history(self):
        rebuild_start = HTML.index("function rebuildActiveChartMarkers")
        rebuild_end = HTML.index("function syncLowerIndicatorPanelVisibility", rebuild_start)
        self.assertIn("activeStrategyId!=='scalping'", HTML[rebuild_start:rebuild_end])
        self.assertIn("state.chartSignalMarkers=buildStrategySignalMarkers(coin,state.chartCandles,interval);", HTML)
        self.assertIn("async function loadOlderTradeCanvasHistory", HTML)
        self.assertIn("function attachTradeCanvasHistoryLoader", HTML)
        self.assertIn("chart.on('visibleRangeChange'", HTML)
        self.assertIn("fetchOlderBinanceChartHistory(coin,interval,beforeOpenMs,historyStartMs,request,pageSize)", HTML)
        self.assertIn("const chart=window.tradeCanvasMirrorChart", HTML)
        ensure_start = HTML.index("async function ensureChartHistoryForSignals")
        ensure_end = HTML.index("function rebuildActiveChartMarkers", ensure_start)
        self.assertNotIn("!state.priceChart", HTML[ensure_start:ensure_end])
        self.assertIn("syncTradeCanvasMirrorHistory(state.chartRaw)", HTML[ensure_start:ensure_end])

    def test_tradecanvas_is_primary_and_lightweight_is_hidden_fallback(self):
        self.assertIn('data-chart-engine="lightweight" hidden', HTML)
        self.assertIn('function activateTradeCanvasPrimary()', HTML)
        self.assertIn('function showLegacyChartFallback()', HTML)
        self.assertIn("document.body.classList.add('tradecanvas-primary','tradecanvas-indicators-active')", HTML)
        self.assertIn("document.body.classList.add('tradecanvas-fallback')", HTML)
        self.assertIn('Основний графік · TradeCanvas', HTML)
        self.assertIn('Резервний графік · Lightweight Charts', HTML)

    def test_pending_load_and_invalid_mirror_input_show_the_legacy_fallback(self):
        self.assertIn("destroyTradeCanvasMirror();", HTML)
        self.assertIn("showLegacyChartFallback();return false;", HTML)
        self.assertIn("showLegacyChartFallback();return false;", HTML)
        self.assertIn("destroyTradeCanvasMirror();showLegacyChartFallback();", HTML)
        self.assertIn("function showLegacyChartFallback()", HTML)

    def test_tradecanvas_mirror_does_not_replace_the_live_chart_on_failure(self):
        self.assertIn("TradeCanvas fallback", HTML)
        self.assertIn("function showLegacyChartFallback()", HTML)
        self.assertIn("if(request===state.chartRequest){destroyTradeCanvasMirror()", HTML)
        self.assertIn("function destroyTradeCanvasMirror()", HTML)

    def test_exactly_one_inline_application_script(self):
        inline = re.findall(r"<script(?![^>]*src=)[^>]*>", HTML, flags=re.I)
        self.assertEqual(len(inline), 1)


if __name__ == "__main__":
    unittest.main()
