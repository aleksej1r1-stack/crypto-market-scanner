import unittest
from pathlib import Path


class DarkTerminalDesignContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("index.html").read_text(encoding="utf-8")

    def test_btc_market_traffic_light_has_three_regimes(self):
        for token in (
            'class="market-signal"',
            'data-market-lamp="bear"',
            'data-market-lamp="neutral"',
            'data-market-lamp="bull"',
            'id="btcTrend"',
            'id="btcPrice"',
            'id="btcChange"',
        ):
            self.assertIn(token, self.html)

    def test_strategy_a_groups_keep_info_controls_and_coin_card_slots(self):
        for token in (
            'id="strategyALong"',
            'id="strategyAHold"',
            'id="strategyAExit"',
            'data-strategy-a-info="long"',
            'data-strategy-a-info="hold"',
            'data-strategy-a-info="exit"',
            'class="strategy-a-badge"',
            'class="strategy-a-reason"',
            "Немає монет у цій групі",
        ):
            self.assertIn(token, self.html)

    def test_coin_cards_use_existing_market_values_and_strategy_json(self):
        for token in (
            "const data=state.strategyA;",
            "const asset=state.data[symbol];",
            "fmtPrice(asset.price)",
            "signed(asset.change24)",
            "item.last_closed_at||data?.last_closed_at",
            "Вхід за Medium-term",
            "Позиція відкрита за Medium-term",
            "Вихід за Medium-term",
        ):
            self.assertIn(token, self.html)

    def test_market_light_is_display_only_and_does_not_change_strategy_rules(self):
        self.assertIn("data-market-lamp", self.html)
        self.assertIn("state.strategyA", self.html)
        self.assertNotIn("calculate_strategy_a_state", self.html)
        self.assertNotIn("strategyAEntryCondition", self.html)
        self.assertNotIn("strategyAExitCondition", self.html)

    def test_phone_first_layout_and_empty_group_are_compact(self):
        self.assertIn("@media(max-width:760px)", self.html)
        self.assertIn(".strategy-a-groups{grid-template-columns:1fr", self.html)
        self.assertIn(".strategy-a-empty{display:block", self.html)
        self.assertIn("overflow-wrap:anywhere", self.html)

    def test_last_closed_candle_remains_and_disclaimer_is_removed(self):
        self.assertIn('id="strategyAUpdated"', self.html)
        self.assertNotIn("не інвестиційна порада", self.html)
        self.assertNotIn("Рішення залишається за користувачем", self.html)

    def test_strategy_group_headings_have_live_counts_and_transparent_stats(self):
        for token in (
            'id="strategyACountLong"',
            'id="strategyACountHold"',
            'id="strategyACountExit"',
            "const count=Object.values(data?.states||{}).filter",
            "counter.textContent='· '+String(count)",
        ):
            self.assertIn(token, self.html)
        self.assertNotIn('class="strategy-a-summary"', self.html)
        self.assertNotIn('class="strategy-a-honesty"', self.html)
        self.assertNotIn("ПЕРЕВІРЕНА СТАТИСТИКА", self.html)

    def test_desktop_has_three_signal_columns_and_two_column_chart_detail(self):
        self.assertIn(".strategy-a-groups{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))", self.html)
        self.assertIn(".chart-layout{grid-template-columns:minmax(0,1.55fr) minmax(310px,.85fr)!important", self.html)
        self.assertIn('<aside class="panel chart-detail">', self.html)
        self.assertIn("@media(max-width:1050px)", self.html)
        self.assertIn(".chart-layout{grid-template-columns:1fr!important}", self.html)

    def test_bottom_quick_navigation_is_absent_per_task046(self):
        self.assertNotIn('class="quick-nav"', self.html)
        self.assertNotIn('href="#nav-market"', self.html)
        self.assertNotIn('href="#nav-flow"', self.html)
        self.assertNotIn('href="#nav-history"', self.html)
        self.assertNotIn('href="#nav-signals"', self.html)
        self.assertEqual(self.html.count("['market','Ринок'"), 1)


if __name__ == "__main__":
    unittest.main()
