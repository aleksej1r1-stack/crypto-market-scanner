import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class StrongRedesignTests(unittest.TestCase):
    def test_compact_first_screen_order_is_explicit(self):
        init = HTML.split("/* TASK-011: reorganize existing dashboard nodes", 1)[1].split("})();", 1)[0]
        order = [
            "nodes.top", "nodes.error", "nodes.traffic",
            "nodes.context", "nodes.btc",
        ]
        positions = [init.index(token) for token in order]
        self.assertEqual(positions, sorted(positions))

    def test_market_context_is_a_four_metric_strip(self):
        self.assertIn(".strong-hero .market-cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))", HTML)
        for element_id in ("fearValue", "marketCap", "marketVolume", "btcDominance"):
            self.assertRegex(HTML, rf'id="{element_id}"')
        self.assertIn('data-strategy-select="classic_4h"', HTML)
        self.assertIn('data-strategy-select="swing"', HTML)

    def test_all_five_detail_tabs_are_defined(self):
        for key, label in (
            ("strategies", "Strategies"), ("market", "Ринок"),
            ("chart", "Графік"), ("whales", "Кити"), ("news", "Новини"),
        ):
            self.assertRegex(HTML, rf"\['{key}','{label}'")
        self.assertIn("role','tablist'", HTML)
        self.assertIn("role','tabpanel'", HTML)

    def test_existing_strategy_a_and_classic_dom_nodes_are_preserved(self):
        for element_id in (
            "strategyABoard", "swingBoard", "strategyACountLong", "strategyACountHold",
            "strategyACountExit", "strategyALong", "strategyAHold",
            "strategyAExit", "btcContextRegime", "btcContextMomentum",
            "longCandidates", "shortCandidates",
        ):
            self.assertRegex(HTML, rf'id="{element_id}"')

    def test_phone_and_desktop_layout_rules_exist(self):
        self.assertIn("@media(min-width:1000px)", HTML)
        self.assertIn("@media(max-width:600px)", HTML)
        self.assertIn("@media(max-width:360px)", HTML)
        self.assertIn("grid-template-columns:repeat(5,minmax(0,1fr))", HTML)

    def test_existing_dashboard_data_and_functions_are_not_removed(self):
        for token in (
            "scanner-data.json", "strategyA=data.strategyA",
            "function refresh(", "function drawChart(",
            "function render()", "function renderStrategyA",
        ):
            self.assertIn(token, HTML)


    def test_exactly_one_inline_script_contains_redesign_and_app(self):
        inline_scripts = re.findall(
            r'<script\b(?![^>]*\bsrc\s*=)[^>]*>([\s\S]*?)</script\s*>',
            HTML,
            flags=re.IGNORECASE,
        )
        self.assertEqual(len(inline_scripts), 1, "Expected exactly one inline application script")
        self.assertIn("function initStrongRedesign", inline_scripts[0])

    def test_external_script_tags_have_no_inline_code(self):
        external_script_bodies = re.findall(
            r'<script\b(?=[^>]*\bsrc\s*=)[^>]*>([\s\S]*?)</script\s*>',
            HTML,
            flags=re.IGNORECASE,
        )
        self.assertTrue(external_script_bodies, "Expected an external script tag")
        for body in external_script_bodies:
            self.assertEqual(body.strip(), "", "A script tag with src must not contain inline code")


if __name__ == "__main__":
    unittest.main()
