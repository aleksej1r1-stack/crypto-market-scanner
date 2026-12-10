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

    def test_chart_resize_tracks_responsive_height_as_well_as_width(self):
        dashboard = Path("index.html").read_text(encoding="utf-8")

        self.assertIn("height=el?.clientHeight||0", dashboard)
        self.assertIn("size=width+'x'+height", dashboard)
        self.assertIn("chart.applyOptions({width,height})", dashboard)


if __name__ == "__main__":
    unittest.main()
