import unittest
from pathlib import Path


class StrategyABrowserContractTests(unittest.TestCase):
    def test_browser_reads_strategy_states_from_scanner_json(self):
        html = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("state.strategyA=data.strategyA||null;", html)
        self.assertIn("Object.entries(data?.states||{})", html)
        self.assertIn("item.status===status", html)
        self.assertIn("renderStrategyABoard();", html)
        self.assertIn("setInterval(()=>refresh(true),300000)", html)

    def test_browser_does_not_recalculate_strategy_a_rules(self):
        html = Path("index.html").read_text(encoding="utf-8")
        self.assertNotIn("calculate_strategy_a_state", html)
        self.assertNotIn("strategyAEntryCondition", html)
        self.assertNotIn("strategyAExitCondition", html)

    def test_three_groups_and_explanations_are_present(self):
        html = Path("index.html").read_text(encoding="utf-8")
        for token in (
            'id="strategyALong"', 'id="strategyAHold"', 'id="strategyAExit"',
            'data-strategy-a-info="long"', 'data-strategy-a-info="hold"',
            'data-strategy-a-info="exit"', 'id="strategyAUpdated"',
        ):
            self.assertIn(token, html)

    def test_non_advisory_disclaimer_block_is_removed(self):
        html = Path("index.html").read_text(encoding="utf-8")
        self.assertNotIn("не інвестиційна порада", html)
        self.assertNotIn("Рішення залишається за користувачем", html)


if __name__ == "__main__":
    unittest.main()
