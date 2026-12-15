import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class MobileCoinTableTests(unittest.TestCase):
    def test_mobile_table_is_block_cards_with_no_horizontal_overflow(self):
        mobile = HTML.split("/* TASK-017 mobile hard reset:", 1)[1].split("</style>", 1)[0]
        self.assertIn("@media(max-width:640px)", mobile)
        self.assertIn("#nav-market .tablewrap{", mobile)
        self.assertIn("overflow-x:hidden!important", mobile)
        self.assertIn("#nav-market .tablewrap table{", mobile)
        self.assertIn("tbody{", mobile)
        self.assertIn("tbody tr[data-s],", mobile)
        self.assertIn("display:block!important", mobile)
        self.assertIn("display:inline-block!important", mobile)
        self.assertIn("width:33.333333%!important", mobile)
        self.assertIn("thead{display:none!important}", mobile)
        self.assertIn("white-space:normal!important", mobile)
        self.assertIn("overflow-wrap:anywhere!important", mobile)

    def test_mobile_first_column_has_no_sticky_or_horizontal_offset(self):
        mobile = HTML.split("/* TASK-017 mobile hard reset:", 1)[1].split("</style>", 1)[0]
        self.assertIn("th:first-child", mobile)
        self.assertIn("td:first-child", mobile)
        self.assertIn("position:static!important", mobile)
        self.assertIn("left:auto!important", mobile)
        self.assertIn("right:auto!important", mobile)
        self.assertIn("inset:auto!important", mobile)
        self.assertIn("transform:none!important", mobile)
        self.assertIn("translate:none!important", mobile)

    def test_fet_selected_row_360px_layout_contract(self):
        # FET and every other symbol use the same data-s row selector; the 360px
        # viewport is inside the <=640px hard-reset breakpoint.
        mobile = HTML.split("/* TASK-017 mobile hard reset:", 1)[1].split("</style>", 1)[0]
        self.assertIn("@media(max-width:640px)", mobile)
        self.assertIn("tbody tr[data-s].active", mobile)
        self.assertIn("tbody tr[data-s]:hover", mobile)
        self.assertIn("width:100%!important", mobile)
        self.assertIn("max-width:100%!important", mobile)
        self.assertIn("overflow-x:hidden!important", mobile)


    def test_all_coin_table_metrics_remain_visible_with_mobile_labels(self):
        for label in ("ЦІНА", "24H", "MA20", "MA50", "MA100", "MA200", "RSI", "VOL ×", "Δ BTC", "FUNDING", "СТАН"):
            self.assertIn('content:"' + label + '"', HTML)
        self.assertIn("td:nth-child(12) .pill", HTML)
        self.assertIn("td:nth-child(1) .small", HTML)

    def test_desktop_table_rules_are_not_replaced(self):
        self.assertIn("table{width:100%;border-collapse:collapse;white-space:nowrap;font-size:12px}", HTML)
        self.assertIn("th:first-child,td:first-child{text-align:left;position:sticky;left:0", HTML)

    def test_existing_coin_data_rendering_and_filters_are_preserved(self):
        self.assertIn("if(f==='long')return setupStatus(d,btc).key==='candidate'", HTML)
        self.assertIn("if(f==='short')return shortStatus(d,btc).key==='candidate'", HTML)
        for ma in ("ma20", "ma50", "ma100", "ma200"):
            self.assertIn("fmt(d." + ma + ",5)", HTML)
        self.assertIn("moneyShort(d.marketCap)", HTML)
        self.assertIn("moneyShort(d.marketVolume24??d.volume24Quote)", HTML)

    def test_task016_silver_style_and_task015_regressions_remain(self):
        self.assertIn("/* TASK-016: Pure Silver", HTML)
        self.assertIn("--bg:#080808!important", HTML)
        self.assertIn("n.titleLanguage==='uk'", HTML)
        self.assertIn("language.textContent='ОРИГІНАЛ EN'", HTML)
        self.assertIn("grid-auto-rows:max-content!important", HTML)

    def test_one_inline_script_and_empty_external_scripts(self):
        tags = re.findall(r"<script\b([^>]*)>([\s\S]*?)</script>", HTML, re.IGNORECASE)
        inline = [(attrs, body) for attrs, body in tags if not re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        external = [(attrs, body) for attrs, body in tags if re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1)
        self.assertTrue(external)
        self.assertTrue(all(not body.strip() for _, body in external))


if __name__ == "__main__":
    unittest.main()
