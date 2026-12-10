import unittest

from strategy_engine import MarketContext, SignalCandidate, StrategyRegistry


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


if __name__ == "__main__":
    unittest.main()
