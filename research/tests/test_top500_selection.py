import unittest

from research.top500_selection import (
    AssetSnapshot,
    eligibility_reason,
    select_top_signals,
)


class Top500SelectionTests(unittest.TestCase):
    def valid_asset(self, **overrides):
        values = dict(
            symbol="AAA",
            market_cap_rank=100,
            rank_snapshot_age_hours=2,
            is_binance_spot_usdt_trading=True,
            is_stablecoin=False,
            is_wrapped_or_bridged=False,
            quote_volume_24h_usdt=8_000_000,
            closed_daily_candles=260,
        )
        values.update(overrides)
        return AssetSnapshot(**values)

    def test_asset_passes_only_when_all_frozen_filters_pass(self):
        self.assertIsNone(eligibility_reason(self.valid_asset(), 1_000))

    def test_missing_historical_rank_is_not_replaced_by_current_rank(self):
        reason = eligibility_reason(self.valid_asset(market_cap_rank=None), 1_000)
        self.assertEqual(reason, "missing_historical_market_cap_rank")

    def test_volume_history_and_spot_filters(self):
        self.assertEqual(
            eligibility_reason(self.valid_asset(quote_volume_24h_usdt=4_999_999), 1_000),
            "24h_quote_volume_below_5m_usdt",
        )
        self.assertEqual(
            eligibility_reason(self.valid_asset(closed_daily_candles=229), 1_000),
            "insufficient_closed_daily_history",
        )
        self.assertEqual(
            eligibility_reason(self.valid_asset(is_binance_spot_usdt_trading=False), 1_000),
            "binance_spot_usdt_not_confirmed_trading",
        )

    def test_stable_wrapped_and_incident_assets_are_excluded(self):
        self.assertEqual(
            eligibility_reason(self.valid_asset(is_stablecoin=True), 1_000),
            "stablecoin",
        )
        self.assertEqual(
            eligibility_reason(self.valid_asset(is_wrapped_or_bridged=True), 1_000),
            "wrapped_or_bridged_token",
        )
        self.assertEqual(
            eligibility_reason(self.valid_asset(incident_start_ms=900), 1_000),
            "active_incident_exclusion",
        )
        self.assertIsNone(
            eligibility_reason(
                self.valid_asset(incident_start_ms=900, incident_clear_ms=1_100),
                1_000,
            )
        )

    def test_top15_uses_frozen_lexicographic_order(self):
        signals = [
            {"symbol": "CCC", "ma20_ma50_spread_pct": 2, "daily_sma200_slope_30d_pct": 3, "rsi14": 55, "quote_volume_24h_usdt": 10},
            {"symbol": "BBB", "ma20_ma50_spread_pct": 3, "daily_sma200_slope_30d_pct": 1, "rsi14": 60, "quote_volume_24h_usdt": 8},
            {"symbol": "AAA", "ma20_ma50_spread_pct": 3, "daily_sma200_slope_30d_pct": 1, "rsi14": 55, "quote_volume_24h_usdt": 8},
        ]
        self.assertEqual([x["symbol"] for x in select_top_signals(signals, open_positions=0)], ["AAA", "BBB", "CCC"])

    def test_position_limit_and_no_signal_queue(self):
        signals = [
            {"symbol": f"C{i:02}", "ma20_ma50_spread_pct": 1, "daily_sma200_slope_30d_pct": 1, "rsi14": 55, "quote_volume_24h_usdt": 10}
            for i in range(20)
        ]
        self.assertEqual(len(select_top_signals(signals, open_positions=0)), 15)
        self.assertEqual(len(select_top_signals(signals, open_positions=12)), 3)
        self.assertEqual(select_top_signals(signals, open_positions=15), [])


if __name__ == "__main__":
    unittest.main()
