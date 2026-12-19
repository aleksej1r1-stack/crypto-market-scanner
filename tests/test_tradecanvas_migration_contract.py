import json
import re
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HTML=(ROOT/'index.html').read_text(encoding='utf-8')
PACKAGE=json.loads((ROOT/'package.json').read_text(encoding='utf-8'))
ENTRY=(ROOT/'src/tradecanvas-entry.js').read_text(encoding='utf-8')
LICENSE=(ROOT/'THIRD_PARTY_LICENSES/TRADECANVAS-MIT-LICENSE.txt').read_text(encoding='utf-8')
TESTS=(ROOT/'.github/workflows/tests.yml').read_text(encoding='utf-8')
DEPLOY=(ROOT/'.github/workflows/ai_market.yml').read_text(encoding='utf-8')
class TradeCanvasMigrationContractTests(unittest.TestCase):
 def test_static_site_script_contract(self):
  tags=re.findall(r'<script\b[^>]*>',HTML,re.I)
  external=[x for x in tags if re.search(r'\bsrc\s*=',x,re.I)]
  inline=[x for x in tags if not re.search(r'\bsrc\s*=',x,re.I)]
  self.assertEqual(len(external),1);self.assertIn('dist/tradecanvas.bundle.js',external[0]);self.assertEqual(len(inline),1)
 def test_old_chart_and_panels_are_removed(self):
  self.assertIn('@tradecanvas/chart',PACKAGE['dependencies'])
  self.assertNotIn('lightweight-charts',PACKAGE['dependencies'])
  self.assertNotIn('lightweight-charts',ENTRY.lower())
  self.assertNotIn('cdn.jsdelivr.net/npm/lightweight-charts',HTML)
  for item in ['id="tradeCanvasChart"','new window.TradeCanvasBundle.ChartWidget']:
   self.assertIn(item,HTML)
  for item in ['id="priceChart"','id="rsiPanel"','id="macdPanel"','id="kdjPanel"','id="obvPanel"','id="stochrsiPanel"','id="cciPanel"','id="adxPanel"','id="chartSettingsPanel"']:
   self.assertNotIn(item,HTML)
 def test_official_mit_license_saved(self):
  self.assertIn('Permission is hereby granted, free of charge',LICENSE)
  self.assertIn('THE SOFTWARE IS PROVIDED "AS IS"',LICENSE)
 def test_static_build_is_used_by_ci_and_pages_deploy(self):
  for workflow in (TESTS,DEPLOY):
   self.assertIn('npm run build:tradecanvas',workflow);self.assertIn('test -s dist/tradecanvas.bundle.js',workflow)
 def test_binance_ohlcv_and_prague_time_are_verified(self):
  for item in ['https://data-api.binance.vision/api/v3/klines?','time:Number(raw[index]?.[0])','volume:Number(raw[index]?.[5])',"chart.setTimeZone('Europe/Prague')","zone!=='Europe/Prague'","received.length!==candles.length"]:
   self.assertIn(item,HTML)
 def test_tradecanvas_loads_binance_and_keeps_intraday_preparing(self):
  for item in ['async function loadTradeCanvasChart()','fetchBinanceChartHistory(coin,interval,request','connectTradeCanvasKline(coin,interval,request)','loadTradeCanvasChart();','Intraday готується']:
   self.assertIn(item,HTML)
 def test_native_strategy_markers_include_prices_and_timeframe_gate(self):
  for item in ['function strategySignalTimeframeMatches','function buildStrategySignalMarkers','function applyTradeCanvasMarkers','chart.setSignalMarkers(markers)','strategySignalTimeframeMatches(state.activeStrategyId,interval)','time:signal.time*1000','fmtPrice(signal.price,state.selected)','LONG','EXIT','HOLD','classic_4h','swing','scalping']:
   self.assertIn(item,HTML)
 def test_binance_history_backfill_and_viewport_are_preserved(self):
  for item in ['async function ensureChartHistoryForSignals()','fetchSignalHistoryBackfillBatch','async function loadOlderTradeCanvasHistory','fetchOlderBinanceChartHistory','chart.prependBars(','chart.getVisibleTimeRange()','chart.setVisibleRange(visible.from,visible.to)']:
   self.assertIn(item,HTML)
 def test_live_binance_websocket_updates_tradecanvas(self):
  for item in ['function connectTradeCanvasKline',"@kline_'+interval",'chart.updateLastBar(bar)','chart.appendBar(bar)']:
   self.assertIn(item,HTML)
 def test_intervals_and_coin_tap_strategy_timeframe_are_preserved(self):
  values=set(re.findall(r'data-chart-interval="([^"]+)"',HTML))
  self.assertEqual(values,{'5m','15m','30m','1h','2h','4h','1d','1w'})
  self.assertIn('setStrategyChartInterval(state.activeStrategyId)',HTML)
 def test_six_indicators_and_custom_kdj_are_wired(self):
  for name in ('rsi','macd','kdj','obv','stochrsi','cci'):self.assertIn(f'data-chart-panel="{name}"',HTML)
  for item in ["chart.addIndicator(type==='kdj'?'cspKdj':type)",'chart.removeIndicator(current)','class CryptoScannerKDJ extends IndicatorBase',"id: 'cspKdj'",'function registerKDJ(chart)']:
   self.assertIn(item,HTML+ENTRY)
 def test_graph_settings_and_indicator_picker_use_tradecanvas(self):
  for item in ['id="chartSettingsToggle"','toolbar.settings','toolbar.indicators','function initChartSettings()']:
   self.assertIn(item,HTML)
 def test_cold_cyan_blue_glow_and_smooth_opening(self):
  for item in ['#42e5f5','rgba(34,211,238,.2)','tradeCanvasReveal','prefers-reduced-motion']:
   self.assertIn(item,HTML)
 def test_no_exchange_api_secrets_added(self):
  for item in ('BINANCE_API_KEY','apiSecret','secretKey'):
   self.assertNotIn(item,PACKAGE.__str__()+ENTRY)
if __name__=='__main__':unittest.main()
