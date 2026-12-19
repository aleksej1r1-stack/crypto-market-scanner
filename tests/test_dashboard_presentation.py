import unittest
from pathlib import Path


HTML = Path("index.html").read_text(encoding="utf-8")


class DashboardPresentationTests(unittest.TestCase):
    def test_market_status_is_in_initial_hero_and_not_footer(self):
        hero = HTML.index("[nodes.top,nodes.error,nodes.btc,nodes.traffic,nodes.context]")
        footer = HTML.index("footer.appendChild(nodes.health)")
        self.assertLess(hero, footer)
        self.assertNotIn("footer.appendChild(nodes.terminal)", HTML)

    def test_server_history_is_in_strategies_not_whales(self):
        self.assertIn("targetNodes['nav-history'],nodes.chart", HTML)
        self.assertIn("'nav-history':'strategies'", HTML)
        self.assertNotIn("targetNodes['nav-history']]],", HTML)
        self.assertIn("sort((a,b)=>Date.parse(b.signal_time||0)-Date.parse(a.signal_time||0))", HTML)
        self.assertIn("}).slice(0,30).join('')", HTML)

    def test_explanation_click_does_not_select_coin_or_scroll_to_chart(self):
        self.assertIn("event.target.closest('.signal-explanation,button,a,summary,input,select,textarea')", HTML)
        self.assertIn("if(event.target.closest('.signal-explanation,button,a,summary,input,select,textarea'))return;const card=event.target.closest('[data-scalping-coin]')", HTML)
        self.assertIn("Чому з’явився сигнал", HTML)

    def test_statistics_have_no_plus_prefix_and_profit_factor_two_decimals(self):
        self.assertIn("n.toLocaleString('uk-UA',{minimumFractionDigits:2,maximumFractionDigits:2})+' USDT'", HTML)
        self.assertIn("n.toFixed(2).replace('.',',')+'%'", HTML)
        self.assertIn("n.toFixed(2).replace('.',','):String(value)", HTML)
        self.assertNotIn("(n>0?'+':'')", HTML)

    def test_prague_time_is_shared_by_market_and_signal_blocks(self):
        self.assertIn("timeZone:'Europe/Prague'", HTML)
        self.assertIn("overview.updated_at||state.analysisUpdated", HTML)
        self.assertIn("formatPragueDateTime(item.signal_time)", HTML)
        self.assertIn("За останньою закритою 4-годинною свічкою", HTML)

    def test_ukrainian_metric_labels_keep_strategy_names(self):
        self.assertIn("Виграшні угоди", HTML)
        self.assertIn("Коефіцієнт прибутку", HTML)
        self.assertIn("Виграшні угоди", HTML)
        self.assertIn("['strategies','Стратегії','Стратегії'", HTML)
        self.assertIn("Medium-term", HTML)
        self.assertIn("Swing", HTML)
        self.assertIn("Scalping", HTML)

    def test_strategy_cards_use_ukrainian_supporting_text_and_keep_strategy_names(self):
        for label in (
            "4 год · Medium-term", "1 день · Swing", "30 хв · Scalping",
            "15 хв / 1 год · Заплановано", "Сигнали за день · Donchian 55/20 + SMA200",
            "Сигнали за 30 хв · BTC / ETH / SOL",
        ):
            self.assertIn(label, HTML)
        for leftover in ("Daily signals", "30-minute signals", "PLANNED", "MEDIUM-TERM"):
            self.assertNotIn(leftover, HTML)
        for strategy in ("<strong>Medium-term</strong>", "<strong>Swing</strong>", "<strong>Scalping</strong>", "<strong>Intraday</strong>"):
            self.assertIn(strategy, HTML)


if __name__ == "__main__":
    unittest.main()
