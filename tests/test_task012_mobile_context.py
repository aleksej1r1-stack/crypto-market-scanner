import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class MobileContextFixTests(unittest.TestCase):
    def test_mobile_context_switches_to_two_by_two_grid(self):
        self.assertRegex(
            HTML,
            r"@media\(max-width:640px\)[\s\S]*?\.strong-hero>\.market-cards\s*\{[^}]*grid-template-columns:repeat\(2,minmax\(0,1fr\)\)",
        )

    def test_mobile_cards_size_to_content_and_allow_text_wrapping(self):
        mobile = HTML.split("@media(max-width:640px)", 1)[1].split("@media(max-width:380px)", 1)[0]
        self.assertIn("min-height:0", mobile)
        self.assertIn("height:auto", mobile)
        self.assertIn("overflow-wrap:anywhere", mobile)
        self.assertIn("white-space:normal", mobile)

    def test_mobile_first_screen_spacing_is_compact(self):
        mobile = HTML.split("@media(max-width:640px)", 1)[1].split("@media(max-width:380px)", 1)[0]
        self.assertIn(".strong-hero .market-signal{min-height:0", mobile)
        self.assertIn(".strong-hero .strategy-a-board{padding:10px", mobile)

    def test_desktop_four_column_context_rule_is_preserved(self):
        self.assertIn(
            ".strong-hero .market-cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr))",
            HTML,
        )

    def test_one_inline_script_and_empty_external_script(self):
        inline = re.findall(
            r"<script\\b(?![^>]*\\bsrc\\s*=)[^>]*>([\\s\\S]*?)</script\\s*>",
            HTML,
            flags=re.IGNORECASE,
        )
        external = re.findall(
            r"<script\\b(?=[^>]*\\bsrc\\s*=)[^>]*>([\\s\\S]*?)</script\\s*>",
            HTML,
            flags=re.IGNORECASE,
        )
        self.assertEqual(len(inline), 1)
        self.assertTrue(external)
        self.assertTrue(all(not body.strip() for body in external))


if __name__ == "__main__":
    unittest.main()
