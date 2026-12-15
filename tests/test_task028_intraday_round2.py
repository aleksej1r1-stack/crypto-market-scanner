from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "research" / "intraday_round2.py"
WORKFLOW = ROOT / ".github" / "workflows" / "task028-intraday-round2.yml"


class Task028FrozenContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.script = SCRIPT.read_text(encoding="utf-8")
        cls.workflow = WORKFLOW.read_text(encoding="utf-8")

    def test_universe_and_costs_are_frozen(self):
        for asset in ["BTC", "TAO", "FET", "RENDER", "VIRTUAL", "GRT", "ETH",
                      "SOL", "INJ", "NEAR", "APT", "SEI", "ACE", "ZEC", "APE"]:
            self.assertIn(f'"{asset}"', self.script)
        self.assertIn("FEE = 0.001", self.script)
        self.assertIn("SLIPPAGE = 0.0005", self.script)
        self.assertIn("ALLOCATION = 0.05", self.script)
        self.assertIn("INITIAL_EQUITY = 10_000.0", self.script)

    def test_all_four_frozen_candidates_exist(self):
        for name in ["MA20/50 reclaim + RSI14", "Supertrend(10,3)",
                     "Donchian 55/20 (1H)", "Volume breakout 20H"]:
            self.assertIn(name, self.script)
        self.assertIn("rsi.between(45,65)", self.script)
        self.assertIn("prior_high55", self.script)
        self.assertIn("2.0*prior_vol20", self.script)
        self.assertIn("st_entry", self.script)

    def test_no_lookahead_and_next_open_execution(self):
        self.assertIn("available_day", self.script)
        self.assertIn("daily_sma200", self.script)
        self.assertIn("next_ts = timestamp + HOUR_MS", self.script)
        self.assertIn("(h.timestamp+HOUR_MS)<=end_ms", self.script)
        self.assertIn('float(row.open) * (1+SLIPPAGE)', self.script)
        self.assertIn('float(row.open) * (1-SLIPPAGE)', self.script)

    def test_selection_rule_is_not_tuned(self):
        self.assertIn('r["half1_return_pct"]>0', self.script)
        self.assertIn('r["half2_return_pct"]>0', self.script)
        self.assertIn('r["max_drawdown_pct"]<35', self.script)
        self.assertIn('pf>1.1', self.script)
        self.assertIn('r["trades"]>=50', self.script)

    def test_temporary_workflow_is_research_only(self):
        self.assertIn("research/intraday-round2", self.workflow)
        self.assertIn("research/intraday_round2.py", self.workflow)
        self.assertNotIn("schedule:", self.workflow)


if __name__ == "__main__":
    unittest.main()
