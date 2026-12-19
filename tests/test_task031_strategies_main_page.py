import json
import re
import unittest
from pathlib import Path

HTML = Path("index.html").read_text(encoding="utf-8")
CATALOG = json.loads(Path("strategy-catalog.json").read_text(encoding="utf-8"))


class StrategiesMainPageTests(unittest.TestCase):
    def test_strategies_menu_replaces_classic_mode(self):
        self.assertIn("['strategies','Стратегії','Стратегії'", HTML)
        self.assertIn('id="strategyChoicePanel" class="strategy-choice-panel"', HTML)
        self.assertNotIn('id="strategyChoicePanel" class="strategy-choice-panel" hidden', HTML)
        self.assertEqual(len(re.findall(r'data-strategy-select=', HTML)), 4)
        for label in ("Medium-term", "Swing", "Scalping", "Intraday"):
            self.assertIn("<strong>" + label + "</strong>", HTML)
        self.assertNotIn("Стратегія A", HTML)
        visible_html = HTML.split("<script>", 1)[0]
        self.assertNotIn("4H", visible_html.replace("24H", ""))

    def test_scalping_is_active_and_intraday_remains_planned(self):
        strategies = {item["id"]: item for item in CATALOG["strategies"]}
        self.assertEqual(strategies["scalping"]["status"], "active")
        self.assertTrue(strategies["scalping"]["enabled"])
        self.assertEqual(strategies["scalping"]["supported_timeframes"], ["30m"])
        self.assertEqual(strategies["intraday"]["status"], "planned")
        self.assertFalse(strategies["intraday"]["enabled"])
        self.assertIn('class="strategy-choice planned"', HTML)

    def test_all_strategy_boards_and_chart_share_strategies_screen(self):
        self.assertIn("nodes.switcher,nodes.strategyA,nodes.swingBoard,nodes.scalpingBoard,targetNodes['nav-history'],nodes.chart", HTML)
        self.assertIn("state.activeStrategyId=selected.id", HTML)
        self.assertIn("render();drawChart();", HTML)
        self.assertIn("state.activeStrategyId==='swing'", HTML)
        self.assertIn("state.activeStrategyId==='scalping'", HTML)
        draw = HTML[HTML.index("function drawChart"):HTML.index("function chartSma200Range")]
        self.assertIn("if(active==='swing'){loadSwingCandlestickChart();return}", draw)
        self.assertIn("if(active==='scalping'){loadScalpingCandlestickChart();return}", draw)
        self.assertIn("await loadTradeCanvasPrimary();", HTML)
        self.assertIn("nodes.signals.hidden=true", HTML)

    def test_interval_selector_is_visible_and_applies_to_all_active_strategy_charts(self):
        self.assertIn('id="chartInterval"', HTML)
        self.assertIn("state.chartInterval", HTML)
        self.assertNotIn("body.swing-chart-mode #chartInterval", HTML)
        self.assertIn("new URLSearchParams({symbol:coin+'USDT',interval,limit:'1000',startTime:String(startMs),endTime:String(endMs)})", HTML)
        self.assertIn("beforeOpenMs-1", HTML)
        self.assertIn("async function fetchOlderBinanceChartHistory", HTML)
        self.assertIn("state.chartLoadedInterval=interval", HTML)
        self.assertIn("intervalLabel", HTML)
        self.assertIn("state.chartSeries.dailySma200", HTML)

    def test_catalog_names_match_the_user_facing_strategy_cards(self):
        strategies = {item["id"]: item for item in CATALOG["strategies"]}
        self.assertEqual(strategies["classic_4h"]["name"], "Medium-term")
        self.assertEqual(strategies["swing"]["name"], "Swing")
        self.assertEqual(strategies["scalping"]["name"], "Scalping")
        self.assertEqual(CATALOG["default_strategy_id"], "classic_4h")

    def test_exactly_one_inline_script_and_empty_external_script_bodies(self):
        tags = re.findall(r"<script([^>]*)>(.*?)</script>", HTML, re.IGNORECASE | re.DOTALL)
        inline = [(attrs, body) for attrs, body in tags if not re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        external = [(attrs, body) for attrs, body in tags if re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1)
        self.assertTrue(external)
        self.assertTrue(all(not body.strip() for _, body in external))


if __name__ == "__main__":
    unittest.main()
