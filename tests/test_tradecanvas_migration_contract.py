import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
PACKAGE = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
ENTRY = (ROOT / "src/tradecanvas-entry.js").read_text(encoding="utf-8")
LICENSE = (ROOT / "THIRD_PARTY_LICENSES/TRADECANVAS-MIT-LICENSE.txt").read_text(encoding="utf-8")
WORKFLOW = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
DEPLOY = (ROOT / ".github/workflows/ai_market.yml").read_text(encoding="utf-8")


class TradeCanvasStepOneContractTests(unittest.TestCase):
    def test_exact_package_and_static_iife_build(self):
        self.assertEqual(PACKAGE["dependencies"]["@tradecanvas/chart"], "3.16.0")
        self.assertIn("esbuild", PACKAGE["devDependencies"])
        self.assertIn("--format=iife", PACKAGE["scripts"]["build:tradecanvas"])
        self.assertIn("--platform=browser", PACKAGE["scripts"]["build:tradecanvas"])
        self.assertIn("npm run build:tradecanvas", WORKFLOW)
        self.assertIn("test -s dist/tradecanvas.bundle.js", WORKFLOW)
        self.assertIn("npm run build:tradecanvas", DEPLOY)
        self.assertIn("test -s dist/tradecanvas.bundle.js", DEPLOY)
        self.assertIn("tradecanvas-bundle-", DEPLOY)

    def test_official_mit_license_text_is_saved(self):
        self.assertIn("Permission is hereby granted, free of charge", LICENSE)
        self.assertIn('THE SOFTWARE IS PROVIDED "AS IS"', LICENSE)

    def test_entry_exports_tradecanvas_widget_and_custom_kdj(self):
        self.assertIn("import { ChartWidget } from '@tradecanvas/chart/widget'", ENTRY)
        self.assertIn("class CryptoScannerKDJ extends IndicatorBase", ENTRY)
        self.assertIn("function registerKDJ(chart)", ENTRY)

    def test_existing_live_chart_remains_active_beside_the_tradecanvas_mirror(self):
        self.assertIn("cdn.jsdelivr.net/npm/lightweight-charts@4.2.2", HTML)
        self.assertIn('id="priceChart"', HTML)
        self.assertIn('id="tradeCanvasMirror"', HTML)
        self.assertIn("new URL('dist/tradecanvas.bundle.js',document.baseURI).href", HTML)
        self.assertIn("function mountTradeCanvasMirror", HTML)
        self.assertIn("function drawChart()", HTML)

    def test_strategy_signals_are_mirrored_with_prices_and_timeframe_gate(self):
        for item in (
            "function applyTradeCanvasSignalMarkers",
            "chart.setSignalMarkers(markers)",
            "chart.setSignalMarkerStyle",
            "side==='LONG'?'long':side==='EXIT'?'short':side==='HOLD'?'neutral'",
            "time=Number(signal.time)*1000,price=Number(signal.candleClose??signal.price)",
            "strategySignalTimeframeMatches(state.activeStrategyId,interval)",
            "buildStrategySignalMarkers(coin,state.chartCandles,interval);applyChartMarkers();",
            "meta:{strategy,interval,side,candleClose:Number(signal.candleClose),priceMatchesCandle:!!signal.priceMatchesCandle}",
        ):
            self.assertIn(item, HTML)

    def test_tradecanvas_oscillators_use_independent_bottom_panes_and_reserved_height(self):
        self.assertIn("chart.addIndicator(type==='kdj'?'cspKdj':type,{},'bottom')", HTML)
        self.assertIn("function tradeCanvasEnabledIndicatorCount()", HTML)
        self.assertIn("const priceHeight=mobile?420:520", HTML)
        self.assertIn("const paneHeight=mobile?82:104", HTML)
        self.assertIn("function tradeCanvasShouldYieldPageScroll(){return window.matchMedia?.('(pointer: coarse)').matches===true;}", HTML)
        self.assertIn("chartOptions:{pageScroll,density:'comfortable'", HTML)
        self.assertIn("chart.setPageScroll(pageScroll)", HTML)
        self.assertNotIn("chart.setPageScroll(false)", HTML)
        self.assertNotIn("chart.scrollBars(23)", HTML)
        self.assertIn("host.dataset.indicatorPanels=String(count)", HTML)
        self.assertIn("function applyTradeCanvasDefaultViewport(chart,host,request)", HTML)
        self.assertIn("const count=Math.min(60,bars.length),first=bars[bars.length-count],last=bars[bars.length-1]", HTML)
        self.assertIn("chart.setVisibleRange(Number(first.time),Number(last.time))", HTML)
        self.assertIn("chart.setAutoScale(true)", HTML)
        self.assertIn("tradeCanvasHostIsVisible(host)", HTML)
        self.assertIn("attributeFilter:['class','style','hidden','aria-selected']", HTML)
        self.assertIn("locale:'uk-UA',messages:window.TradeCanvasBundle.uk", HTML)
        self.assertIn("toolbar.symbol", HTML)
        self.assertIn("toolbar.indicators", HTML)
        self.assertIn("indicatorLegend:false,statusBar:false,selectionToolbar:false", HTML)
        self.assertIn("Number(signal.candleClose??signal.price)", HTML)
        self.assertNotIn('tradeCanvasAudit', HTML)
        self.assertNotIn("targetBars=Math.max(42,Math.min(120", HTML)
        self.assertIn("rightMargin:2", HTML)
        self.assertIn("density:'comfortable',barLayout:'golden'", HTML)
        self.assertIn("widget.setSettings({volumeVisible:true})", HTML)
        self.assertIn("'grid.horizontal.color':'rgba(145,160,184,.08)'", HTML)
        self.assertIn("'grid.vertical.color':'rgba(145,160,184,.06)'", HTML)
        self.assertIn("chart.setTimeFormatter((time,context)=>formatTradeCanvasAxisTime(time,context,interval))", HTML)
        self.assertIn("formatTradeCanvasAxisTime(time,context,interval)", HTML)
        self.assertIn("arrowSize:7,showLabel:true", HTML)
        self.assertIn("const fromIndex=Number(event.payload?.from)", HTML)
        self.assertIn("const fromTime=fromIndex<0?oldest+fromIndex*intervalMs", HTML)
        self.assertIn("chartOptions:{pageScroll,density:'comfortable',barLayout:'golden',rightMargin:2}", HTML)
        self.assertIn("overflow:visible;border-radius:9px;background:#05070c", HTML)


    def test_collapsed_chart_settings_does_not_expand_coin_price_layout(self):
        self.assertIn("#chartSettingsPanel[hidden]{display:none!important", HTML)
        self.assertIn("settingsPanel.hidden=!isPrice||settingsToggle?.getAttribute('aria-expanded')!=='true'", HTML)
        self.assertNotIn("'#chartSettingsPanel'", HTML[HTML.index("const priceParts="):HTML.index("priceParts.forEach")])
        self.assertIn("b.setAttribute('aria-expanded','false');p.hidden=true;p.classList.remove('is-closing','is-open')", HTML)

    def test_exactly_one_inline_application_script(self):
        tags = re.findall(r"<script\b[^>]*>", HTML, flags=re.I)
        inline = [tag for tag in tags if not re.search(r"\bsrc\s*=", tag, flags=re.I)]
        self.assertEqual(len(inline), 1)


if __name__ == "__main__":
    unittest.main()
