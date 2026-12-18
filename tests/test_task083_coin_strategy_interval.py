from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


def function_body(name):
    start = HTML.index(f"function {name}(")
    opening = HTML.index("{", start)
    depth = 0
    quote = None
    escaped = False
    for index in range(opening, len(HTML)):
        char = HTML[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ("'", '"') or char == chr(96):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return HTML[start:index + 1]
    raise AssertionError(f"Unclosed JavaScript function: {name}")


class Task083CoinStrategyIntervalTests(unittest.TestCase):
    def test_every_coin_selection_restores_the_active_strategy_native_interval(self):
        select = function_body("selectCoin")
        self.assertIn("setStrategyChartInterval(state.activeStrategyId)", select)
        self.assertLess(select.index("setStrategyChartInterval(state.activeStrategyId)"), select.index("drawChart()"))

    def test_native_intervals_match_the_three_active_strategies(self):
        setter = function_body("setStrategyChartInterval")
        for expected in ("classic_4h:'4h'", "swing:'1d'", "scalping:'30m'"):
            self.assertIn(expected, setter)
        self.assertIn("control.value=interval", setter)
        self.assertIn("syncBinanceIntervalButtons()", setter)

    def test_manual_interval_changes_remain_available_after_coin_selection(self):
        handler_start = HTML.index("$('chartInterval').addEventListener")
        handler_end = HTML.index("function syncBinanceIntervalButtons()", handler_start)
        handler = HTML[handler_start:handler_end]
        button_start = HTML.index("document.querySelectorAll('[data-chart-interval]')")
        button_end = HTML.index("document.querySelectorAll('[data-chart-panel]')", button_start)
        buttons = HTML[button_start:button_end]
        self.assertIn("state.chartInterval=e.target.value", handler)
        self.assertIn("state.chartInterval=value", buttons)
        self.assertIn("$('chartInterval').value=value", buttons)
        self.assertNotIn("setStrategyChartInterval", handler)
        self.assertNotIn("setStrategyChartInterval", buttons)

    def test_market_table_and_signal_group_cards_use_the_same_coin_selection_path(self):
        self.assertIn("$('rows').onclick=e=>{const tr=e.target.closest('tr[data-s]');if(tr)selectCoin(tr.dataset.s,true)}", HTML)
        self.assertIn("const card=event.target.closest('[data-coin]')", HTML)
        self.assertIn("if(COINS.includes(symbol))selectCoin(symbol,true)", HTML)
        self.assertIn("selectCoin(card.dataset.scalpingCoin)", HTML)

    def test_only_one_inline_application_script_and_strategy_chart_contract_remain(self):
        tags = [part.split(">", 1)[0] for part in HTML.lower().split("<script")[1:]]
        self.assertEqual(sum("src=" not in tag for tag in tags), 1)
        self.assertIn("function strategySignalTimeframeMatches", HTML)
        self.assertIn("function loadSwingCandlestickChart", HTML)
        self.assertIn("function loadScalpingCandlestickChart", HTML)


if __name__ == "__main__":
    unittest.main()
