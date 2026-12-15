import unittest
from pathlib import Path


class DegradedModeAndHistoryDisclosureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("index.html").read_text(encoding="utf-8")

    def test_missing_btc_keeps_available_coin_table_rendered(self):
        self.assertIn("BTC недоступний · сигнали вимкнені; доступні монети показані", self.html)
        self.assertIn("if(!state.data.BTC||state.data.BTC.error){const firstAvailable", self.html)
        self.assertIn("drawRows();renderCandidateBoard();renderEarlyBoard();renderFlowBoard()", self.html)

    def test_missing_btc_does_not_throw_from_refresh(self):
        start = self.html.index("async function refresh(options=false)")
        end = self.html.index("async function updatePrices()", start)
        block = self.html[start:end]
        self.assertNotIn("throw Error(state.data.BTC", block)
        self.assertIn("firstAvailable", block)

    def test_win_rate_is_explicitly_a_local_experiment(self):
        self.assertIn("Локальна успішність (експеримент)", self.html)
        self.assertIn("Це локальний експеримент браузера, не статистика стратегії", self.html)


if __name__ == "__main__":
    unittest.main()
