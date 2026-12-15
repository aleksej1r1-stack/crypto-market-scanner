import re
import unittest
from pathlib import Path


class PureSilverStyleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("index.html").read_text(encoding="utf-8")
        cls.style = cls.html[cls.html.rfind("/* TASK-016: Pure Silver"):cls.html.rfind("</style>")]

    def test_pure_silver_palette_is_neutral_not_blue(self):
        self.assertIn("--bg:#080808!important", self.style)
        self.assertIn("--panel:#121212!important", self.style)
        self.assertIn("rgba(235,235,235,.105)", self.style)
        self.assertIn("border:1px solid rgba(222,222,222,.43)!important", self.style)
        self.assertIn("0 0 25px rgba(230,230,230,.2)", self.style)
        self.assertNotIn("rgba(190,205,224", self.style)
        self.assertNotIn("#aab8ce", self.style)

    def test_active_tab_and_headings_have_silver_highlight(self):
        self.assertIn(".strong-tab[aria-selected=\"true\"]", self.style)
        self.assertIn("border-color:rgba(255,255,255,.9)!important", self.style)
        self.assertIn("color:#f3f3f3!important", self.style)

    def test_task015_news_and_whale_fixes_are_preserved(self):
        self.assertIn("n.titleLanguage==='uk'", self.html)
        self.assertIn("language.textContent='ОРИГІНАЛ EN'", self.html)
        self.assertIn("grid-auto-rows:max-content!important", self.html)
        self.assertIn("#flowGrid .flow-card,#whaleActivityGrid .flow-card,#whalePeriodGrid .flow-card", self.html)

    def test_mobile_two_by_two_grid_is_preserved(self):
        self.assertIn("grid-template-columns:repeat(2,minmax(0,1fr))", self.html)
        self.assertIn("/* TASK-012 mobile 2×2 grid and text wrapping remain untouched. */", self.style)

    def test_one_inline_script_and_empty_external_script_tags(self):
        tags = re.findall(r"<script\b([^>]*)>([\s\S]*?)</script>", self.html, re.IGNORECASE)
        inline = [(attrs, body) for attrs, body in tags if not re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        external = [(attrs, body) for attrs, body in tags if re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1)
        self.assertTrue(all(not body.strip() for _, body in external))


if __name__ == "__main__":
    unittest.main()
