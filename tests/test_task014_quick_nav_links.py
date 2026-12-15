import re
import unittest
from pathlib import Path


class QuickNavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dashboard = Path("index.html").read_text(encoding="utf-8")

    def test_all_nine_quick_links_exist_in_the_expected_order(self):
        expected = [
            ("nav-market", "Ринок"), ("nav-signals", "LONG / SHORT"),
            ("nav-flow", "Потік покупок"), ("nav-whales", "Рух китів"),
            ("nav-capital", "Потік капіталу"), ("nav-early", "Раннє виявлення"),
            ("nav-history", "Історія сигналів"), ("nav-comment", "Коментар ринку"),
            ("nav-news", "Криптоновини"),
        ]
        links = re.findall(r'<a href="#(nav-[^"]+)">([^<]+)</a>', self.dashboard)
        self.assertEqual(links, expected)

    def test_all_five_tabs_are_defined(self):
        for key in ("market", "classic", "chart", "whales", "news"):
            self.assertIn("['" + key + "'", self.dashboard)
        for definition in (
            "['market','Ринок'", "['classic','Classic'", "['chart','Графік'",
            "['whales','Кити'", "['news','Новини'",
        ):
            self.assertEqual(self.dashboard.count(definition), 1)

    def test_every_quick_link_maps_to_its_owning_tab(self):
        expected = {
            "nav-market": "market", "nav-signals": "classic",
            "nav-flow": "whales", "nav-whales": "whales",
            "nav-capital": "whales", "nav-early": "whales",
            "nav-history": "whales", "nav-comment": "news", "nav-news": "news",
        }
        for target, tab in expected.items():
            self.assertIn("'" + target + "':'" + tab + "'", self.dashboard)

    def test_navigation_activates_tab_opens_section_and_scrolls(self):
        self.assertIn("quick.addEventListener('click'", self.dashboard)
        self.assertIn("event.preventDefault()", self.dashboard)
        self.assertIn("activate(tabKey)", self.dashboard)
        self.assertIn("target.open=true", self.dashboard)
        self.assertIn("target.scrollIntoView({behavior:reduceMotion?'auto':'smooth',block:'start'})", self.dashboard)

    def test_missing_or_empty_targets_receive_an_honest_empty_state(self):
        self.assertIn("if(!target)target=makeFallbackTarget(id,label);", self.dashboard)
        self.assertIn("ensureHonestContent(target)", self.dashboard)
        self.assertIn("Наразі немає доступного вмісту для цього розділу.", self.dashboard)

    def test_tab_controls_keep_accessible_tab_semantics(self):
        for contract in (
            "setAttribute('role','tablist')", "setAttribute('role','tab')",
            "setAttribute('role','tabpanel')", "setAttribute('aria-selected'",
        ):
            self.assertIn(contract, self.dashboard)

    def test_exactly_one_inline_script_and_empty_external_script_body(self):
        scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", self.dashboard, re.DOTALL | re.IGNORECASE)
        inline = [body for attrs, body in scripts if not re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        external = [body for attrs, body in scripts if re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1, "Dashboard must contain exactly one inline script")
        self.assertTrue(external, "Expected the existing external chart library script")
        self.assertTrue(all(not body.strip() for body in external), "External script tags must have empty bodies")


if __name__ == "__main__":
    unittest.main()
