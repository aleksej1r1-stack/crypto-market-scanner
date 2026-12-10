import unittest

from strategy_engine import (MarketContext, SignalCandidate, StrategyRegistry,\n                             assess_candidate_risk, calculate_position_size)


class FakeStrategy:
    id = "fake"
    version = "1.0"
    enabled = True
    supported_timeframes = ("4h",)
    supported_market_modes = ("SPOT", "FUTURES")

    def evaluate(self, context):
        return [SignalCandidate(
            strategy_id=self.id, strategy_version=self.version,
            symbol=context.symbol, timeframe=context.timeframe, side="LONG",
            entry=100.0, stop_loss=95.0, take_profit=110.0,
            market_mode=context.market_mode, score=80.0,
            reasons=("test condition",),
        )]


class StrategyRegistryTests(unittest.TestCase):
    def setUp(self):
        self.context = MarketContext(symbol="BTC", timeframe="4h", candles=())
        self.registry = StrategyRegistry()

    def test_register_and_evaluate_supported_strategy(self):
        self.registry.register(FakeStrategy())
        results = self.registry.evaluate(self.context)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].strategy_id, "fake")
        self.assertEqual(results[0].market_mode, "SPOT")

    def test_strategy_can_evaluate_spot_and_futures_as_separate_contexts(self):
        self.registry.register(FakeStrategy())
        for mode in ("SPOT", "FUTURES"):
            context = MarketContext(symbol="BTC", timeframe="4h", candles=(), market_mode=mode)
            results = self.registry.evaluate(context)
            self.assertEqual(len(results), 1)
            self.assertEqual(results[0].market_mode, mode)

    def test_skip_unsupported_market_mode(self):
        strategy = FakeStrategy()
        strategy.supported_market_modes = ("SPOT",)
        self.registry.register(strategy)
        futures = MarketContext(symbol="BTC", timeframe="4h", candles=(), market_mode="FUTURES")
        self.assertEqual(self.registry.evaluate(futures), [])

    def test_reject_candidate_from_wrong_market_mode(self):
        strategy = FakeStrategy()
        strategy.evaluate = lambda context: [SignalCandidate(
            strategy_id="fake", strategy_version="1.0", symbol="BTC", timeframe="4h",
            side="LONG", entry=100.0, stop_loss=95.0, take_profit=110.0,
            market_mode="FUTURES",
        )]
        self.registry.register(strategy)
        with self.assertRaisesRegex(ValueError, "market mode"):
            self.registry.evaluate(self.context)

    def test_reject_invalid_market_mode(self):
        self.registry.register(FakeStrategy())
        context = MarketContext(symbol="BTC", timeframe="4h", candles=(), market_mode="MARGIN")
        with self.assertRaisesRegex(ValueError, "Unsupported market mode"):
            self.registry.evaluate(context)

    def test_reject_strategy_without_declared_market_modes(self):
        strategy = FakeStrategy()
        strategy.supported_market_modes = ()
        with self.assertRaisesRegex(ValueError, "supported_market_modes"):
            self.registry.register(strategy)

    def test_skip_unsupported_timeframe(self):
        self.registry.register(FakeStrategy())
        other = MarketContext(symbol="BTC", timeframe="1m", candles=())
        self.assertEqual(self.registry.evaluate(other), [])

    def test_reject_duplicate_strategy_id(self):
        self.registry.register(FakeStrategy())
        with self.assertRaises(ValueError):
            self.registry.register(FakeStrategy())

    def test_reject_invalid_long_price_order(self):
        strategy = FakeStrategy()
        strategy.evaluate = lambda context: [SignalCandidate(
            strategy_id="fake", strategy_version="1.0", symbol="BTC", timeframe="4h",
            side="LONG", entry=100.0, stop_loss=105.0, take_profit=110.0,
        )]
        self.registry.register(strategy)
        with self.assertRaises(ValueError):
            self.registry.evaluate(self.context)

    def test_skip_disabled_strategy(self):
        strategy = FakeStrategy()
        strategy.enabled = False
        self.registry.register(strategy)
        self.assertEqual(self.registry.evaluate(self.context), [])


class RiskAssessmentTests(unittest.TestCase):
    def candidate(self, side="LONG", entry=100.0, stop=95.0, target=110.0):
        return SignalCandidate(
            strategy_id="risk-test", strategy_version="1.0", symbol="BTC",
            timeframe="4h", side=side, entry=entry, stop_loss=stop,
            take_profit=target,
        )

    def test_long_risk_reward_and_cost_adjustment(self):
        result = assess_candidate_risk(
            self.candidate(), max_stop_distance_pct=6.0,
            min_reward_risk=1.5, estimated_round_trip_cost_bps=10.0,
        )
        self.assertAlmostEqual(result.gross_reward_risk, 2.0)
        self.assertAlmostEqual(result.stop_distance_pct, 5.0)
        self.assertAlmostEqual(result.risk_per_unit, 5.1)
        self.assertAlmostEqual(result.reward_per_unit, 9.9)
        self.assertAlmostEqual(result.estimated_net_reward_risk, 9.9 / 5.1)
        self.assertTrue(result.passed)

    def test_short_geometry_is_directionally_correct(self):
        result = assess_candidate_risk(
            self.candidate("SHORT", 100.0, 105.0, 90.0),
            max_stop_distance_pct=6.0, min_reward_risk=1.5,
        )
        self.assertAlmostEqual(result.gross_reward_risk, 2.0)
        self.assertTrue(result.passed)

    def test_reject_stop_distance_over_limit(self):
        result = assess_candidate_risk(
            self.candidate(), max_stop_distance_pct=4.0, min_reward_risk=1.0,
        )
        self.assertFalse(result.passed)
        self.assertIn("stop_distance_exceeds_limit", result.reasons)

    def test_reject_net_reward_risk_below_minimum(self):
        result = assess_candidate_risk(
            self.candidate(), max_stop_distance_pct=6.0, min_reward_risk=2.0,
            estimated_round_trip_cost_bps=20.0,
        )
        self.assertFalse(result.passed)
        self.assertIn("net_reward_risk_below_minimum", result.reasons)

    def test_reject_costs_that_consume_all_reward(self):
        result = assess_candidate_risk(
            self.candidate(), max_stop_distance_pct=6.0, min_reward_risk=0.1,
            estimated_round_trip_cost_bps=1100.0,
        )
        self.assertFalse(result.passed)
        self.assertIn("estimated_costs_exceed_gross_reward", result.reasons)

    def test_reject_invalid_price_geometry(self):
        with self.assertRaisesRegex(ValueError, "geometry"):
            assess_candidate_risk(
                self.candidate(stop=101.0), max_stop_distance_pct=6.0,
                min_reward_risk=1.0,
            )

    def test_reject_invalid_risk_limits_and_costs(self):
        for kwargs in (
            {"max_stop_distance_pct": 0, "min_reward_risk": 1},
            {"max_stop_distance_pct": 5, "min_reward_risk": 0},
            {"max_stop_distance_pct": 5, "min_reward_risk": 1,
             "estimated_round_trip_cost_bps": -1},
        ):
            with self.assertRaises(ValueError):
                assess_candidate_risk(self.candidate(), **kwargs)

    def test_position_size_uses_risk_budget(self):
        self.assertAlmostEqual(
            calculate_position_size(risk_budget=25.0, risk_per_unit=5.0), 5.0
        )

    def test_position_size_respects_optional_quantity_cap(self):
        self.assertAlmostEqual(
            calculate_position_size(risk_budget=100.0, risk_per_unit=2.0,
                                    max_quantity=10.0), 10.0
        )

    def test_position_size_rejects_invalid_inputs(self):
        for kwargs in (
            {"risk_budget": 0, "risk_per_unit": 1},
            {"risk_budget": 1, "risk_per_unit": 0},
            {"risk_budget": 1, "risk_per_unit": 1, "max_quantity": 0},
        ):
            with self.assertRaises(ValueError):
                calculate_position_size(**kwargs)


if __name__ == "__main__":
    unittest.main()
