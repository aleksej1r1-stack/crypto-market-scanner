import json
import re
import unittest
from pathlib import Path

HTML = Path("index.html").read_text(encoding="utf-8")
CATALOG = json.loads(Path("strategy-catalog.json").read_text(encoding="utf-8"))


class StrategiesMenuTask036Tests(unittest.TestCase):
    def test_four_strategy_choices_and_states(self):
        self.assertIn("['strategies','Strategies','Strategies'", HTML)
        self.assertEqual(len(re.findall(r'data-strategy-select=', HTML)), 4)
        for label in ("Medium-term", "Swing", "Scalping", "Intraday"):
            self.assertIn("<strong>" + label + "</strong>", HTML)
        intraday = re.search(r'<button[^>]*data-strategy-select="intraday"[^>]*>(.*?)</button>', HTML, re.S)
        self.assertIsNotNone(intraday)
        self.assertIn("disabled", intraday.group(0))
        self.assertIn("Готується", intraday.group(1))
        self.assertIn("strategy-choice planned", intraday.group(0))

    def test_strategies_menu_starts_collapsed_and_toggles(self):
        self.assertIn('id="strategyChoicePanel" class="strategy-choice-panel"', HTML)
        self.assertNotIn('id="strategyChoicePanel" class="strategy-choice-panel" hidden', HTML)
        self.assertIn("strategyMenu.hidden=key!=='strategies'", HTML)
        self.assertIn("strategyMenu.hidden=false", HTML)
        self.assertIn("aria-expanded", HTML)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_strategy_screen_contains_three_boards_and_chart(self):
        self.assertIn("nodes.switcher,nodes.strategyA,nodes.swingBoard,nodes.scalpingBoard,nodes.chart", HTML)
        for node in ('id="strategyALong"', 'id="swingLong"', 'id="scalpingLong"', 'id="chartInterval"'):
            self.assertIn(node, HTML)
        # The chart now maps every supported interval through a lookup table.
        # Keep this assertion aligned with the current implementation rather than
        # requiring the obsolete 4h-only ternary removed by PR #94.
        self.assertIn("intervalLabel=({'1m':'1 хв'", HTML)
        self.assertIn("'4h':'4 год'", HTML)
        self.assertIn("'1M':'1 місяць'", HTML)
        self.assertIn("String(interval).toUpperCase()", HTML)
        self.assertNotIn("interval.toUpperCase()", HTML)

    def test_visible_legacy_labels_are_removed(self):
        self.assertNotIn("Стратегія A", HTML)
        visible_html = HTML.split("<script>", 1)[0]
        self.assertNotIn("4H", visible_html.replace("24H", ""))
        self.assertNotIn("СЕРЕДНЬОСТРОКОВА", HTML)
        self.assertIn('<strong>Medium-term</strong>', HTML)

    def test_exactly_one_inline_script(self):
        tags = re.findall(r"<script([^>]*)>(.*?)</script>", HTML, re.I | re.S)
        inline = [body for attrs, body in tags if not re.search(r"\bsrc\s*=", attrs, re.I)]
        external = [body for attrs, body in tags if re.search(r"\bsrc\s*=", attrs, re.I)]
        self.assertEqual(len(inline), 1)
        self.assertTrue(external)
        self.assertTrue(all(not body.strip() for body in external))

    def test_catalog_keeps_only_three_active_and_intraday_planned(self):
        strategies = {x["id"]: x for x in CATALOG["strategies"]}
        self.assertEqual(set(strategies), {"classic_4h", "swing", "scalping", "intraday"})
        self.assertEqual({k for k, v in strategies.items() if v["enabled"] and v["status"] == "active"},
                         {"classic_4h", "swing", "scalping"})
        self.assertEqual(strategies["intraday"]["status"], "planned")
        self.assertFalse(strategies["intraday"]["enabled"])
        self.assertEqual(strategies["classic_4h"]["supported_timeframes"], ["4h"])


if __name__ == "__main__":
    unittest.main()
