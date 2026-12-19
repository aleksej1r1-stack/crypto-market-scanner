import unittest
from market_overview import build_market_overview

class MarketOverviewTests(unittest.TestCase):
    def test_btc_trend_and_atr_percentage(self):
        assets=[{"symbol":"BTC","spot":{"close":110,"ma20":105,"ma50":100,"atr14":1.1}}]
        result=build_market_overview(assets,[],"2026-12-19T12:00:00+00:00")
        self.assertEqual(result["btc_trend"],"up")
        self.assertAlmostEqual(result["atr14_pct"],1.0)
        self.assertEqual(result["volatility_timeframe"],"4h")

    def test_downtrend_and_sideways_are_distinct(self):
        down=build_market_overview([{"symbol":"BTC","spot":{"close":90,"ma20":95,"ma50":100,"atr14":2}}],[],None)
        sideways=build_market_overview([{"symbol":"BTC","spot":{"close":102,"ma20":105,"ma50":100,"atr14":2}}],[],None)
        self.assertEqual(down["btc_trend"],"down")
        self.assertEqual(sideways["btc_trend"],"sideways")

    def test_counts_only_long_hold_exit_records(self):
        history=[{"side":"LONG"},{"side":"HOLD"},{"side":"EXIT"},{"side":"LONG"},{"side":"NEUTRAL"}]
        result=build_market_overview([],history,"stamp")
        self.assertEqual(result["signal_counts"],{"LONG":2,"HOLD":1,"EXIT":1})
        self.assertIsNone(result["btc_trend"])
        self.assertIsNone(result["atr14_pct"])

    def test_invalid_btc_metrics_do_not_create_fake_values(self):
        result=build_market_overview([{"symbol":"BTC","spot":{"close":0,"ma20":None,"ma50":float("nan"),"atr14":4}}],[],"stamp")
        self.assertIsNone(result["btc_trend"])
        self.assertIsNone(result["atr14_pct"])

if __name__=="__main__":
    unittest.main()
