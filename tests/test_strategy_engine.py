import unittest

from strategy_engine import MarketContext, SignalCandidate, StrategyRegistry


class FakeStrategy:
    id = "fake"
    version = "1.0"
    enabled = True
    supported_timeframes = ("4h",)

    def evaluate(self, context):
        return [SignalCandidate(
            strategy_id=self.id, strategy_version=self.version,
            symbol=context.symbol, timeframe=context.timeframe, side="LONG",
            entry=100.0, stop_loss=95.0, take_profit=110.0, score=80.0,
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
