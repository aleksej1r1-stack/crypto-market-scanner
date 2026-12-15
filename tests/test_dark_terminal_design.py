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
            "Вхід за стратегією A",
            "Позиція відкрита за правилами A",
            "Вихід за правилами A",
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

    def test_last_closed_candle_and_non_advisory_disclaimer_remain_visible(self):
        self.assertIn('id="strategyAUpdated"', self.html)
        self.assertIn("не інвестиційна порада", self.html)
        self.assertIn("Рішення залишається за користувачем", self.html)


if __name__ == "__main__":
    unittest.main()
