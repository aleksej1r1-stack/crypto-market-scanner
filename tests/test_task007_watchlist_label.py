import unittest
from pathlib import Path


class WatchlistLabelTests(unittest.TestCase):
    def test_market_header_and_initial_counter_match_fifteen_assets(self):
        html = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("Ринок · 15 монет", html)
        self.assertIn('id="coinCount">0 / 15', html)
        self.assertNotIn("15 монет + BTC", html)
        self.assertNotIn("0 / 16", html)
        self.assertIn("' / '+COINS.length", html)


if __name__ == "__main__":
    unittest.main()
