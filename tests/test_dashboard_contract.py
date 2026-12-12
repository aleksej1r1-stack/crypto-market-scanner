import ast
import re
import unittest
from pathlib import Path


class DashboardContractTests(unittest.TestCase):
    def test_dashboard_coin_list_matches_backend_watchlist(self):
        scanner = Path("scanner.py").read_text(encoding="utf-8")
        dashboard = Path("index.html").read_text(encoding="utf-8")

        backend_match = re.search(r"^COINS=(\[.*?\])$", scanner, re.MULTILINE)
        dashboard_match = re.search(
            r"const COINS=(\[.*?\]);", dashboard
        )
        self.assertIsNotNone(backend_match, "Backend COINS list was not found")
        self.assertIsNotNone(dashboard_match, "Dashboard COINS list was not found")

        backend_coins = ast.literal_eval(backend_match.group(1))
        dashboard_coins = ast.literal_eval(dashboard_match.group(1))

        self.assertEqual(
            dashboard_coins,
            backend_coins,
            "Dashboard and backend must expose the same ordered asset list",
        )

    def test_irys_uses_okx_data_without_fake_taker_markers(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("provider:s.provider||'Binance Spot'", dashboard)
        self.assertIn("wss://ws.okx.com/ws/v5/public", dashboard)
        self.assertIn("wss://ws.okx.com/ws/v5/business", dashboard)
        self.assertIn("cs.setMarkers(coin==='IRYS'?[]:orderFlowMarkers(raw));", dashboard)
        self.assertIn("flowAvailable:false", dashboard)

    def test_global_market_medium_change_uses_yellow_strength_color(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("strength==='СЕРЕДНЯ ЗМІНА'?'var(--yellow)'", dashboard)

    def test_log_scale_toggle_is_connected_to_price_scale(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn('data-indicator="logScale"', dashboard)
        self.assertIn("mode:enabled.logScale?1:0", dashboard)

    def test_indicator_panels_follow_visibility_toggles(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("$('rsiPanel').hidden=!enabled.rsi", dashboard)
        self.assertIn("$('macdPanel').hidden=!enabled.macd", dashboard)
        self.assertIn("$('adxPanel').hidden=!enabled.adx", dashboard)
        self.assertIn("show('rsi',enabled.rsi)", dashboard)
        self.assertIn("['macdHist','macdLine','macdSignal'].forEach(k=>show(k,enabled.macd))", dashboard)
        self.assertIn("['adx','diPlus','diMinus'].forEach(k=>show(k,enabled.adx))", dashboard)

    def test_chart_panels_share_time_range_and_center_latest_candle(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("syncChartTimeScales([pc,rc,mc,ac])", dashboard)
        self.assertIn("target.timeScale().setVisibleLogicalRange(range)", dashboard)
        self.assertIn("chart.timeScale().setVisibleLogicalRange({from:Math.max(-1,lastIndex-half),to:lastIndex+half})", dashboard)

    def test_live_candle_updates_price_volume_and_indicators(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("state.candleSeries?.update(candle)", dashboard)
        self.assertIn("state.volumeSeries?.update({time,value:+k.v", dashboard)
        self.assertIn("refreshLiveChartIndicators(time)", dashboard)

    def test_chart_resize_tracks_responsive_height_as_well_as_width(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("height=el?.clientHeight||0", dashboard)
        self.assertIn("size=width+'x'+height", dashboard)
        self.assertIn("chart.applyOptions({width,height})", dashboard)


    def test_chart_mouse_wheel_zoom_is_enabled_without_wheel_scrolling(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("handleScale:{axisPressedMouseMove:true,mouseWheel:true,pinch:true}", dashboard)
        self.assertIn("handleScroll:{", dashboard)
        self.assertIn("mouseWheel:false", dashboard)


if __name__ == "__main__":
    unittest.main()
