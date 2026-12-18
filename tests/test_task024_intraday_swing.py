"""TASK-024 frozen intraday/swing engine regression tests."""
import json
import os
import unittest
from pathlib import Path
import sys
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research.intraday_swing_backtest import (
    BAR_MS,
    FEE_BPS,
    INITIAL_EQUITY,
    MAX_POSITIONS,
    POSITION_PCT,
    SLIPPAGE_BPS,
    prepare_signals,
    rsi_wilder,
    simulate_portfolio,
    sma,
    run_research,
)


def candle(timestamp, open_price=100.0, close_price=101.0, low_price=99.0):
    return {
        "timestamp": timestamp,
        "open": open_price,
        "high": max(open_price, close_price) + 1,
        "low": low_price,
        "close": close_price,
        "volume": 1000.0,
        "quote_volume": 100000.0,
        "close_time": timestamp + BAR_MS["1d"] - 1,
    }


class FrozenRuleTests(unittest.TestCase):
    def test_frozen_cost_and_position_parameters(self):
        self.assertEqual(FEE_BPS, 10.0)
        self.assertEqual(SLIPPAGE_BPS, 5.0)
        self.assertEqual(POSITION_PCT, 5.0)
        self.assertEqual(MAX_POSITIONS, 15)
        self.assertEqual(INITIAL_EQUITY, 10000.0)

    def test_sma_warmup_and_values(self):
        self.assertEqual(sma([1.0, 2.0, 3.0, 4.0], 3), [None, None, 2.0, 3.0])

    def test_rsi_wilder_warmup_and_flat_series(self):
        values = rsi_wilder([100.0] * 20, 14)
        self.assertTrue(all(value is None for value in values[:14]))
        self.assertEqual(values[14], 50.0)
        self.assertEqual(values[19], 50.0)

    def test_signal_arrays_are_same_length_and_have_no_warmup_entries(self):
        rows = [candle(i * BAR_MS["1d"]) for i in range(260)]
        entries, exits = prepare_signals(rows, "swing")
        self.assertEqual(len(entries), len(rows))
        self.assertEqual(len(exits), len(rows))
        self.assertFalse(any(entries[:200]))
        self.assertFalse(any(exits[:50]))

    def test_entry_and_exit_execute_on_next_exact_bar_open(self):
        step = BAR_MS["1d"]
        rows = [
            candle(0, 100, 101, 99),
            candle(step, 110, 111, 109),
            candle(2 * step, 120, 121, 119),
            candle(3 * step, 130, 131, 129),
        ]
        data = {"BTC": {"rows": rows, "signals": ([True, False, False, False], [False, True, False, False])}}
        result = simulate_portfolio(data, interval="1d", start_ms=0, end_ms=4 * step)
        self.assertEqual(result["trade_count"], 1)
        trade = result["trades"][0]
        self.assertEqual(trade["entry_timestamp"], step)
        self.assertEqual(trade["exit_timestamp"], 2 * step)
        self.assertAlmostEqual(trade["entry_price"], 110.0 * 1.0005)
        self.assertAlmostEqual(trade["exit_price"], 120.0 * 0.9995)
        self.assertAlmostEqual(trade["allocated_cash"], 500.0)
        self.assertEqual(trade["exit_reason"], "MA20_MA50_CROSS_DOWN")

    def test_portfolio_never_exceeds_fifteen_positions(self):
        step = BAR_MS["1d"]
        rows = [candle(i * step) for i in range(4)]
        data = {
            f"A{i:02d}": {
                "rows": rows,
                "signals": ([True, False, False, False], [False, False, False, False]),
            }
            for i in range(16)
        }
        result = simulate_portfolio(data, interval="1d", start_ms=0, end_ms=4 * step)
        self.assertLessEqual(result["max_open_positions"], 15)
        self.assertEqual(result["max_open_positions"], 15)


@unittest.skipUnless(os.getenv("GITHUB_ACTIONS") == "true", "Binance historical integration runs only in GitHub Actions")
class BinanceHistoricalIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory(prefix="task024-") as directory:
            cls.report = run_research(Path(directory))
        summary = json.loads(json.dumps(cls.report))
        for result in summary.get("results", {}).values():
            result.pop("trades", None)
        print("TASK024_CI_SUMMARY=" + json.dumps(summary, ensure_ascii=False, separators=(",", ":")))

    def test_historical_research_reports_completed_or_honest_incomplete_status(self):
        self.assertIn(self.report["status"], {"COMPLETED", "INCOMPLETE_DATA"})
        self.assertEqual(self.report["universe"], [
            "BTC", "TAO", "FET", "RENDER", "VIRTUAL", "GRT", "ETH", "SOL",
            "INJ", "NEAR", "APT", "SEI", "ACE", "ZEC", "APE",
        ])
        if self.report["status"] == "INCOMPLETE_DATA":
            self.assertNotIn("swing_main", self.report["results"])
            self.assertLess(self.report["assets_downloaded"], self.report["assets_expected"])


if __name__ == "__main__":
    unittest.main()
