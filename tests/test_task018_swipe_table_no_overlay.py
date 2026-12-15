import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class SwipeTableNoOverlayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        marker = "/* TASK-018: mobile coin table keeps horizontal swipe"
        cls.mobile = HTML.split(marker, 1)[1].split("</style>", 1)[0]

    def test_mobile_table_uses_horizontal_scrolling_not_cards(self):
        self.assertIn("@media(max-width:640px)", self.mobile)
        self.assertIn("overflow-x:auto!important", self.mobile)
        self.assertIn("-webkit-overflow-scrolling:touch!important", self.mobile)
        self.assertIn("display:table!important", self.mobile)
        self.assertIn("display:table-header-group!important", self.mobile)
        self.assertIn("display:table-row-group!important", self.mobile)
        self.assertIn("min-width:900px!important", self.mobile)
        self.assertNotIn("display:inline-block!important", self.mobile)
        self.assertNotIn("thead{display:none", self.mobile)

    def test_first_column_is_sticky_and_opaque_in_every_row_state(self):
        self.assertIn("th:first-child", self.mobile)
        self.assertIn("td:first-child", self.mobile)
        self.assertIn("position:sticky!important", self.mobile)
        self.assertIn("left:0!important", self.mobile)
        self.assertIn("background:#202020!important", self.mobile)
        self.assertIn("opacity:1!important", self.mobile)
        self.assertIn("isolation:isolate!important", self.mobile)
        self.assertIn("tbody tr:hover td:first-child", self.mobile)
        self.assertIn("tbody tr.active td:first-child", self.mobile)

    def test_header_and_selected_row_have_opaque_consistent_backgrounds(self):
        self.assertIn("top:0!important", self.mobile)
        self.assertIn("z-index:8!important", self.mobile)
        self.assertIn("tbody tr:hover td,#nav-market", self.mobile)
        self.assertIn("tbody tr.active td{background:#292e35!important}", self.mobile)
        self.assertIn("background:#292e35!important", self.mobile)
        self.assertIn("tbody tr.active td:first-child", self.mobile)

    def test_desktop_table_and_data_renderer_remain_unchanged(self):
        self.assertIn("table{width:100%;border-collapse:collapse;white-space:nowrap;font-size:12px}", HTML)
        self.assertIn("th:first-child,td:first-child{text-align:left;position:sticky;left:0", HTML)
        self.assertIn("fmtPrice(d.price,s)", HTML)
        self.assertIn("signed(d.change24)", HTML)

    def test_table_metrics_remain_present(self):
        for metric in ("MA20", "MA50", "MA100", "MA200", "RSI", "Обсяг ×", "Δ до BTC", "Funding", "Стан"):
            self.assertIn(metric, HTML)
        self.assertIn("td:nth-child(12) .pill", HTML)

    def test_exactly_one_inline_script_and_empty_external_scripts(self):
        tags = re.findall(r"<script\b([^>]*)>([\s\S]*?)</script>", HTML, re.IGNORECASE)
        inline = [(attrs, body) for attrs, body in tags if "src=" not in attrs]
        external = [(attrs, body) for attrs, body in tags if "src=" in attrs]
        self.assertEqual(len(inline), 1)
        self.assertTrue(external)
        self.assertTrue(all(not body.strip() for _, body in external))

    def test_task017_card_layout_marker_is_removed(self):
        self.assertNotIn("TASK-017 mobile hard reset", HTML)


if __name__ == "__main__":
    unittest.main()
