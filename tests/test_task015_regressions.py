import re
import unittest
from pathlib import Path


class Task015RegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("index.html").read_text(encoding="utf-8")
        cls.inline_scripts = re.findall(
            r"<script\\b(?![^>]*\\bsrc=)[^>]*>([\\s\\S]*?)</script>",
            cls.html,
            re.IGNORECASE,
        )

    def test_news_uses_translated_title_and_marks_english_fallback(self):
        self.assertEqual(len(self.inline_scripts), 1)
        script = self.inline_scripts[0]
        self.assertIn("n.titleLanguage==='uk'", script)
        self.assertIn("n.originalTitle||n.title||''", script)
        self.assertIn("isEnglishOriginal=!translated&&/[A-Za-z]/.test(title)", script)
        self.assertIn("language.textContent='ОРИГІНАЛ EN'", script)
        self.assertIn("news.push({...n,title,isEnglishOriginal})", script)

    def test_whale_boards_use_content_sized_rows_and_cards(self):
        for selector in ("#flowGrid", "#whaleActivityGrid", "#whalePeriodGrid"):
            self.assertIn(selector, self.html)
        self.assertIn("grid-auto-rows:max-content!important", self.html)
        self.assertIn("align-content:start!important", self.html)
        self.assertIn("height:auto!important", self.html)
        self.assertIn("min-height:0!important", self.html)

    def test_external_chart_script_remains_external_and_single_inline_script(self):
        tags = re.findall(r"<script\\b[^>]*>", self.html, re.IGNORECASE)
        inline_tags = [
            tag for tag in tags
            if not re.search(r"\\bsrc=", tag, re.IGNORECASE)
        ]
        self.assertEqual(len(inline_tags), 1)
        self.assertEqual(len(re.findall(r"</script>", self.html, re.IGNORECASE)), 2)


if __name__ == "__main__":
    unittest.main()
