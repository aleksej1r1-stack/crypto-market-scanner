import json
import re
import unittest
from pathlib import Path


HTML = Path("index.html").read_text(encoding="utf-8")
CATALOG = json.loads(Path("strategy-catalog.json").read_text(encoding="utf-8"))


class StrategiesMainPageTests(unittest.TestCase):
    """Keep the strategy-first dashboard presentation and legacy calculations separate."""
    def test_strategy_cards_replace_classic_mode_on_main_page(self):
        self.assertIn('data-strategy-select="classic_4h"', HTML)
        self.assertIn('data-strategy-select="swing"', HTML)
        self.assertIn("Середньострокова · 4H", HTML)
        self.assertIn("Стратегія A", HTML)
        self.assertIn("Swing · Donchian 55/20", HTML)
        self.assertNotIn("Classic 4H", HTML)
        self.assertNotIn('id="strategySelect"', HTML)
        self.assertIn("['strategies','Стратегії'", HTML)

    def test_scalping_is_active_and_intraday_remains_planned(self):
        strategies = {item["id"]: item for item in CATALOG["strategies"]}
        self.assertEqual(strategies["scalping"]["status"], "active")
        self.assertTrue(strategies["scalping"]["enabled"])
        self.assertEqual(strategies["scalping"]["supported_timeframes"], ["30m"])
        self.assertEqual(strategies["scalping"]["supported_market_modes"], ["SPOT"])
        self.assertEqual(strategies["intraday"]["status"], "planned")
        self.assertFalse(strategies["intraday"]["enabled"])
        self.assertIn("Готується", strategies["intraday"]["description"])
        self.assertIn('class="strategy-choice planned"', HTML)

    def test_strategy_a_and_swing_boards_are_separate_and_selectable(self):
        self.assertIn("nodes.switcher,nodes.strategyA,nodes.swingBoard", HTML)
        self.assertIn("state.activeStrategyId=selected.id", HTML)
        self.assertIn("render();drawChart();", HTML)
        self.assertIn("state.activeStrategyId==='swing'", HTML)
        self.assertIn("loadSwingCandlestickChart();return", HTML)

    def test_legacy_classic_long_short_score_panel_is_not_visible(self):
        self.assertIn("nodes.signals.hidden=true", HTML)
        self.assertNotIn("['nav-signals','LONG / SHORT']", HTML)
        self.assertNotIn("'nav-signals':'classic'", HTML)
        self.assertNotIn("targetNodes['nav-signals']", HTML)

    def test_medium_term_chart_timeframe_selector_and_daily_swing_chart_remain(self):
        self.assertIn('id="chartInterval"', HTML)
        self.assertIn("state.chartInterval", HTML)
        self.assertIn("interval=1d&limit=500", HTML)
        self.assertIn("state.chartLoadedInterval='1d'", HTML)

    def test_catalog_names_match_the_user_facing_strategy_cards(self):
        strategies = {item["id"]: item for item in CATALOG["strategies"]}
        self.assertEqual(strategies["classic_4h"]["name"], "Середньострокова · 4H")
        self.assertEqual(strategies["swing"]["name"], "Swing · Donchian 55/20")
        self.assertEqual(CATALOG["default_strategy_id"], "classic_4h")

    def test_exactly_one_inline_script_and_empty_external_script_bodies(self):
        tags = re.findall(r"<script([^>]*)>(.*?)</script>", HTML, re.IGNORECASE | re.DOTALL)
        inline = [(attrs, body) for attrs, body in tags if not re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        external = [(attrs, body) for attrs, body in tags if re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1)
        self.assertTrue(external)
        self.assertTrue(all(not body.strip() for _, body in external))


if __name__ == "__main__":
    unittest.main()
