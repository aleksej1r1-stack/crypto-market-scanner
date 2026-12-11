import unittest

from scalping_strategy import ScalpingStrategy, ema, rsi, vwap
from strategy_engine import Candle, MarketContext, StrategyRegistry


def make_candles(direction="up", count=60, step=60):
    result = []
    price = 100.0
    for index in range(count):
        drift = 0.025 if direction == "up" else -0.025
        wobble = 0.018 if index % 2 == 0 else -0.018
        previous = price
        price = previous + drift + wobble
        volume = 250.0 if index == count - 1 else 100.0
        result.append(Candle(
            timestamp=(index + 1) * step,
            open=previous,
            high=max(previous, price) + 0.06,
            low=min(previous, price) - 0.06,
            close=price,
            volume=volume,
        ))
    return tuple(result)


def make_context(timeframe="1m", direction="up", closed=True, market_mode="SPOT"):
    one = make_candles(direction, step=60)
    five = make_candles(direction, step=300)
    fifteen = make_candles(direction, step=900)
    primary = one if timeframe == "1m" else five
    return MarketContext(
        symbol="BTCUSDT",
        timeframe=timeframe,
        candles=primary,
        market_mode=market_mode,
        metadata={
            "closed_candles_only": closed,
            "candles_1m": one,
            "candles_5m": five,
            "candles_15m": fifteen,
        },
    )


class IndicatorTests(unittest.TestCase):
    def test_ema(self):
        self.assertAlmostEqual(ema([1, 2, 3, 4, 5], 3), 4.0)

    def test_rsi_is_bounded(self):
        value = rsi([100 + i + (0.2 if i % 2 else 0) for i in range(20)])
        self.assertIsNotNone(value)
        self.assertGreaterEqual(value, 0)
        self.assertLessEqual(value, 100)

    def test_vwap_uses_volume_weighting(self):
        candles = (
            Candle(1, 10, 11, 9, 10, 1),
            Candle(2, 20, 21, 19, 20, 3),
        )
        self.assertAlmostEqual(vwap(candles, 2), 17.0)


class ScalpingStrategyTests(unittest.TestCase):
    def setUp(self):
        self.strategy = ScalpingStrategy()

    def test_generates_long_from_aligned_closed_timeframes(self):
        result = self.strategy.evaluate(make_context("1m", "up"))
        self.assertEqual(len(result), 1)
        signal = result[0]
        self.assertEqual(signal.side, "LONG")
        self.assertLess(signal.stop_loss, signal.entry)
        self.assertLess(signal.entry, signal.take_profit)
        self.assertEqual(signal.strategy_id, "scalping")

    def test_generates_short_from_aligned_closed_timeframes(self):
        result = self.strategy.evaluate(make_context("5m", "down"))
        self.assertEqual(len(result), 1)
        signal = result[0]
        self.assertEqual(signal.side, "SHORT")
        self.assertGreater(signal.stop_loss, signal.entry)
        self.assertGreater(signal.entry, signal.take_profit)

    def test_rejects_unclosed_candle_feed(self):
        self.assertEqual(self.strategy.evaluate(make_context(closed=False)), ())

    def test_rejects_missing_15m_trend_filter(self):
        context = make_context()
        context = MarketContext(
            symbol=context.symbol, timeframe=context.timeframe,
            candles=context.candles, metadata={"closed_candles_only": True,
                "candles_1m": context.metadata["candles_1m"],
                "candles_5m": context.metadata["candles_5m"]},
        )
        self.assertEqual(self.strategy.evaluate(context), ())

    def test_rejects_invalid_timeframe(self):
        context = make_context()
        context = MarketContext(
            symbol=context.symbol, timeframe="15m", candles=context.candles,
            metadata=context.metadata,
        )
        self.assertEqual(self.strategy.evaluate(context), ())

    def test_registry_accepts_scalping_for_1m_and_5m(self):
        registry = StrategyRegistry()
        registry.register(self.strategy)
        for timeframe in ("1m", "5m"):
            self.assertEqual(len(registry.evaluate(make_context(timeframe))), 1)

    def test_futures_and_spot_are_separate_signal_contexts(self):
        registry = StrategyRegistry()
        registry.register(self.strategy)
        for mode in ("SPOT", "FUTURES"):
            result = registry.evaluate(make_context(market_mode=mode))
            self.assertEqual(result[0].market_mode, mode)

    def test_rejects_bad_candle_order(self):
        context = make_context()
        bad = list(context.candles)
        bad[-1] = Candle(1, 100, 101, 99, 100, 100)
        invalid = MarketContext(
            symbol=context.symbol, timeframe=context.timeframe,
            candles=tuple(bad), metadata=context.metadata,
        )
        self.assertEqual(self.strategy.evaluate(invalid), ())

    def test_invalid_configuration_is_rejected(self):
        with self.assertRaises(ValueError):
            ScalpingStrategy(min_stop_distance_pct=2.0, max_stop_distance_pct=1.0)


if __name__ == "__main__":
    unittest.main()
