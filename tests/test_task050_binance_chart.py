from pathlib import Path
import re
import unittest


class Task050BinanceChartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = Path("index.html").read_text(encoding="utf-8")

    def test_binance_price_summary_and_intervals_exist(self):
        for token in ('class="price-hero"', 'data-chart-interval="1h"',
                      'data-chart-interval="2h"', 'data-chart-interval="4h"',
                      'data-chart-interval="1d"', 'data-chart-interval="1w"'):
            self.assertIn(token, self.html)

    def test_chart_ma_readout_is_removed_but_candle_details_remain(self):
        self.assertNotIn('id="chartMaPanel"', self.html)
        self.assertNotIn('id="chartMaValues"', self.html)
        self.assertNotIn('id="chartMaCross"', self.html)
        self.assertIn('id="candleInfo"', self.html)
        for period in (20, 50, 100, 200):
            self.assertIn(f'data-indicator="ma{period}"', self.html)

    def test_six_lower_indicator_panels_are_selectable(self):
        for token in ('data-chart-panel="macd"', 'data-chart-panel="rsi"',
                      'data-chart-panel="kdj"', 'data-chart-panel="obv"',
                      'data-chart-panel="stochrsi"', 'data-chart-panel="cci"',
                      'function renderExtraChart', 'function selectChartPanel'):
            self.assertIn(token, self.html)

    def test_no_duplicate_currency_prefix_in_money_formatting(self):
        self.assertIn("if(kind==='money')return moneyShort(n);", self.html)
        self.assertIn("const moneyValue=value=>value==null?'немає даних':moneyShort(value);", self.html)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_protected_coin_tabs_strategies_and_chart_behaviors_remain(self):
        for token in ('id="coin-tab-price"', 'id="coin-tab-info"',
                      'id="coin-tab-data"', 'function setupStatus(',
                      'function shortStatus(', 'function buildStrategySignalMarkers(',
                      'id="chartInterval"', 'data-indicator="strategySignals"',
                      "focusSelectedCoinChart()"):
            self.assertIn(token, self.html)
        self.assertIn('data-strategy-select="intraday"', self.html)
        self.assertIn('Готується', self.html)

    def test_one_inline_script_and_existing_external_script(self):
        scripts = re.findall(r"<script\b([^>]*)>([\s\S]*?)</script>", self.html, re.I)
        inline = [body for attrs, body in scripts if not re.search(r"\bsrc\s*=", attrs)]
        self.assertEqual(len(inline), 1)
        self.assertTrue(inline[0].strip())
        self.assertTrue(any(re.search(r"\bsrc\s*=", attrs) and not body.strip()
                            for attrs, body in scripts))


if __name__ == "__main__":
    unittest.main()
