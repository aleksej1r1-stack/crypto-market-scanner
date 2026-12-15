import unittest
from pathlib import Path


class CandidateBoardAndEntryPlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("index.html").read_text(encoding="utf-8")

    def test_candidate_panels_filter_only_real_candidates(self):
        start = self.html.index("function renderCandidateBoard(){")
        end = self.html.index("function renderEarlyBoard(){", start)
        block = self.html[start:end]
        self.assertIn(".filter(x=>x.plan.key==='candidate')", block)
        self.assertNotIn(".filter(x=>x.plan.key!=='unknown')", block)
        self.assertIn("const longs=makeRows('long'),shorts=makeRows('short')", block)

    def test_full_coin_table_remains_independent_of_candidate_panels(self):
        start = self.html.index("function drawRows(){")
        end = self.html.index("function ", start + 20)
        block = self.html[start:end]
        self.assertIn("COINS.filter(s=>", block)

    def test_detail_panel_shows_both_directions_and_no_btc_trade_plan(self):
        start = self.html.index("function drawDetails(){")
        end = self.html.index("function sma(values,period)", start)
        block = self.html[start:end]
        self.assertIn("if(d.symbol==='BTC')", block)
        self.assertIn("entryPlan(d,state.data.BTC,'long')", block)
        self.assertIn("entryPlan(d,state.data.BTC,'short')", block)
        self.assertIn("ПЛАН '+side", block)


if __name__ == "__main__":
    unittest.main()
