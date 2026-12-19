import re
import unittest
from pathlib import Path


class SwingModeContractTests(unittest.TestCase):
    def test_scanner_publishes_separate_server_calculated_swing_payload(self):
        scanner = Path("scanner.py").read_text(encoding="utf-8")
        self.assertIn('"swing":{"calculated_at"', scanner)
        self.assertIn('"timeframe":"1d"', scanner)
        self.assertIn('"states":swing_by_symbol', scanner)
        self.assertIn('from swing_donchian import calculate_swing_state', scanner)

    def test_browser_keeps_server_signal_states_and_only_calculates_display_lines(self):
        html = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("state.swing=data.swing||null;", html)
        self.assertIn("const data=state.swing,states=data?.states||{};", html)
        self.assertNotIn("calculate_swing_state", html)
        self.assertIn("state.scalping=data.scalping||null;", html)
        self.assertIn("const data=state.swing,states=data?.states||{};", html)
        self.assertIn("candles.slice(i-55,i)", html)
        self.assertIn("candles.slice(i-20,i)", html)
        self.assertNotIn("calculate_scalping_state", html)

    def test_swing_mode_is_available_but_other_modes_are_planned(self):
        html = Path("index.html").read_text(encoding="utf-8")
        catalog = Path("strategy-catalog.json").read_text(encoding="utf-8")
        self.assertIn('"id": "swing"', catalog)
        self.assertIn('"status": "active"', catalog)
        self.assertIn("Готується.", catalog)
        self.assertIn("state.activeStrategyId==='swing'", html)
        self.assertIn('id="swingBoard"', html)

    def test_swing_groups_remain_and_verified_statistics_disclaimer_is_removed(self):
        html = Path("index.html").read_text(encoding="utf-8")
        for token in ('id="swingLong"', 'id="swingHold"', 'id="swingExit"',
                      'data-strategy-statistics="swing"',
                      'data-stat="win_rate_pct"', 'data-stat="profit_factor"',
                      'data-stat="max_drawdown_pct"', 'data-stat="net_pnl_usdt"',
                      "Сигнали 1D · лише закриті свічки"):
            self.assertIn(token, html)
        self.assertNotIn('id="swingReturn"', html)
        self.assertNotIn("219.97", html)
        self.assertNotIn("Історичні результати не гарантують майбутньої дохідності.", html)
        self.assertNotIn('class="strategy-a-legal"', html)

    def test_html_keeps_one_inline_script_and_one_empty_external_script(self):
        html = Path("index.html").read_text(encoding="utf-8")
        scripts = re.findall(r"<script\b([^>]*)>([\s\S]*?)</script>", html, re.IGNORECASE)
        inline = [(attrs, body) for attrs, body in scripts if not re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        external = [(attrs, body) for attrs, body in scripts if re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1)
        self.assertEqual(len(external), 1)
        self.assertEqual(external[0][1].strip(), "")


if __name__ == "__main__":
    unittest.main()
