import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class BlackPlatinumVipStyleTests(unittest.TestCase):
    def test_platinum_palette_and_metallic_surfaces_are_present(self):
        vip = HTML.split("/* TASK-013: Black Platinum VIP visual theme", 1)[1].split("</style>", 1)[0]
        for token in (
            "--bg:#050608", "--panel:#101216", "--line:rgba(207,218,232,.28)",
            "linear-gradient(155deg,#090b0f 0%,#050608 58%,#101318 100%)",
            "rgba(197,210,228,.30)", "rgba(225,234,245,.58)",
            ".strong-tab[aria-selected=\"true\"]",
        ):
            self.assertIn(token, vip)

    def test_mobile_two_by_two_grid_and_wrapping_are_preserved(self):
        mobile = HTML.split("@media(max-width:640px)", 1)[1].split("@media(max-width:380px)", 1)[0]
        self.assertIn("grid-template-columns:repeat(2,minmax(0,1fr))", mobile)
        self.assertIn("height:auto", mobile)
        self.assertIn("overflow-wrap:anywhere", mobile)
        self.assertIn("white-space:normal", mobile)

    def test_existing_signal_colors_remain_semantic(self):
        vip = HTML.split("/* TASK-013: Black Platinum VIP visual theme", 1)[1].split("</style>", 1)[0]
        self.assertIn(".pill.good{color:var(--green)", vip)
        self.assertIn(".pill.bad{color:var(--red)", vip)
        self.assertIn(".pill.wait{color:var(--yellow)", vip)

    def test_exactly_one_inline_script_and_empty_external_scripts(self):
        inline = re.findall(
            r"<script\b(?![^>]*\bsrc\s*=)[^>]*>([\s\S]*?)</script\s*>",
            HTML, flags=re.IGNORECASE,
        )
        external = re.findall(
            r"<script\b(?=[^>]*\bsrc\s*=)[^>]*>([\s\S]*?)</script\s*>",
            HTML, flags=re.IGNORECASE,
        )
        self.assertEqual(len(inline), 1)
        self.assertTrue(external)
        self.assertTrue(all(not body.strip() for body in external))

    def test_existing_mobile_css_block_is_not_rewritten_by_vip_override(self):
        self.assertIn("/* TASK-012: compact mobile market context; desktop layout remains unchanged */", HTML)
        self.assertIn("/* TASK-013: Black Platinum VIP visual theme — CSS only */", HTML)


if __name__ == "__main__":
    unittest.main()
