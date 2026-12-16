from pathlib import Path
import re
import unittest


class Task049BinanceCoinTabsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("index.html").read_text(encoding="utf-8")

    def test_coin_screen_has_three_accessible_tabs(self):
        for token in (
            'id="coin-tab-price"',
            'id="coin-tab-info"',
            'id="coin-tab-data"',
            'role="tablist"',
            'id="coin-info-panel"',
            'id="coin-data-panel"',
        ):
            self.assertIn(token, self.html)

    def test_coin_selection_opens_price_tab_without_changing_chart_selection(self):
        self.assertIn("setCoinScreenTab('price');", self.html)
        self.assertIn("state.selected=s;", self.html)
        self.assertIn("drawChart();", self.html)
        self.assertIn("focusSelectedCoinChart();", self.html)

    def test_missing_market_metrics_are_labelled_honestly(self):
        self.assertIn("немає даних", self.html)
        self.assertIn("Максимум за 24 години", self.html)
        self.assertIn("Історичний максимум", self.html)
        self.assertIn("джерело або розподіл за розміром угод ще не підключено", self.html)

    def test_unavailable_coin_does_not_leave_previous_coin_values_visible(self):
        self.assertIn("if(!d||d.error){", self.html)
        self.assertIn("Для '+escapeHtml(state.selected)+' наразі немає доступних ринкових даних.", self.html)

    def test_task046_removals_and_protected_controls_remain(self):
        self.assertNotIn('class="quick-nav"', self.html)
        self.assertNotIn('href="#nav-market"', self.html)
        self.assertIn('id="chartInterval"', self.html)
        self.assertIn('data-indicator="ma20"', self.html)
        self.assertIn('data-indicator="strategySignals"', self.html)
        self.assertIn("function setupStatus(", self.html)
        self.assertIn("function shortStatus(", self.html)
        self.assertIn("function buildStrategySignalMarkers(", self.html)

    def test_exactly_one_inline_script_and_empty_external_script_body(self):
        scripts = re.findall(
            r"<script\b([^>]*)>([\s\S]*?)</script>",
            self.html,
            re.IGNORECASE,
        )
        inline = [body for attrs, body in scripts if not re.search(r"\bsrc\s*=", attrs)]
        self.assertEqual(len(inline), 1)
        self.assertTrue(inline[0].strip())
        self.assertTrue(any(re.search(r"\bsrc\s*=", attrs) and not body.strip() for attrs, body in scripts))


if __name__ == "__main__":
    unittest.main()
