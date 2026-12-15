import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class MobileCoinTableTests(unittest.TestCase):
    def test_mobile_table_switches_to_compact_cards_without_horizontal_scroll(self):
        mobile = HTML.split("/* TASK-017:", 1)[1]
        self.assertIn("@media(max-width:640px)", mobile)
        self.assertIn("#nav-market .tablewrap{", mobile)
        self.assertIn("overflow:visible!important", mobile)
        self.assertIn("grid-template-columns:minmax(0,1.15fr) minmax(0,1fr) minmax(0,.78fr)", mobile)
        self.assertIn("thead{display:none!important}", mobile)
        self.assertIn("white-space:normal!important", mobile)
        self.assertIn("overflow-wrap:anywhere!important", mobile)

    def test_active_mobile_row_resets_sticky_column_and_horizontal_offset(self):
        self.assertIn('tbody tr[data-s].active', HTML)
        self.assertIn('tbody tr[data-s].active > td', HTML)
        self.assertIn('position:relative!important', HTML)
        self.assertIn('position:static!important', HTML)
        self.assertIn('left:auto!important', HTML)
        self.assertIn('right:auto!important', HTML)
        self.assertIn('inset:auto!important', HTML)
        self.assertIn('transform:none!important', HTML)
        self.assertIn('border-left-width:1px!important', HTML)

    def test_mobile_coin_row_fix_applies_to_every_symbol_not_only_btc(self):
        self.assertNotIn('tr[data-s="BTC"]', HTML)
        self.assertIn('tbody tr[data-s],', HTML)
        self.assertIn('tbody tr[data-s].active,', HTML)
        self.assertIn('overflow-x:hidden!important', HTML)
        self.assertIn('width:100%!important', HTML)
        self.assertIn('max-width:100%!important', HTML)
        self.assertIn('box-sizing:border-box!important', HTML)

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
