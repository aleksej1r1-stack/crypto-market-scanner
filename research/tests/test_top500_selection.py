import unittest
from research.top500_selection import (
    rolling_quote_volume,
    volume_universe,
    signal_sort_key,
    select_available_signals,
    is_excluded_asset,
)

class VolumeUniverseTests(unittest.TestCase):
    def test_rolling_volume_requires_six_closed_bars(self):
        self.assertIsNone(rolling_quote_volume([1,2,3,4,5]))
        self.assertEqual(rolling_quote_volume([1,2,3,4,5,6]),21)

    def test_liquidity_then_top500_and_tie_break(self):
        rows=[("BBB",5_000_000),("AAA",5_000_000),("CCC",4_999_999)]
        self.assertEqual(volume_universe(rows,top_n=2),["AAA","BBB"])

    def test_signal_ranking_is_frozen_lexicographic(self):
        rows=[
          {"symbol":"BBB","spread":3,"slope":1,"rsi":60,"volume":9},
          {"symbol":"AAA","spread":3,"slope":1,"rsi":55,"volume":8},
          {"symbol":"CCC","spread":2,"slope":9,"rsi":55,"volume":99},
        ]
        self.assertEqual([x["symbol"] for x in sorted(rows,key=signal_sort_key)],["AAA","BBB","CCC"])

    def test_position_slots_and_no_queue(self):
        rows=[{"symbol":f"C{i}","spread":1,"slope":1,"rsi":55,"volume":5_000_000} for i in range(20)]
        self.assertEqual(len(select_available_signals(rows,open_positions=12)),3)
        self.assertEqual(select_available_signals(rows,open_positions=15),[])

    def test_stable_wrapped_and_leveraged_exclusions(self):
        self.assertTrue(is_excluded_asset("USDC"))
        self.assertTrue(is_excluded_asset("WBTC"))
        self.assertTrue(is_excluded_asset("BTCUP"))
        self.assertFalse(is_excluded_asset("ETH"))

if __name__=="__main__": unittest.main()
