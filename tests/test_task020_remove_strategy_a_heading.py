import re
import unittest
from pathlib import Path

HTML = Path("index.html").read_text(encoding="utf-8")


class RemoveStrategyAHeadingTests(unittest.TestCase):
    def test_medium_term_board_has_no_legacy_strategy_name_or_timeframe_label(self):
        board = HTML.split('<section id="strategyABoard"', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("Стратегія A", board)
        self.assertNotIn("4H", board)
        self.assertIn('aria-label="Сигнали Medium-term"', board)
        self.assertIn("Сигнали · лише закриті свічки", board)

    def test_long_hold_exit_groups_keep_single_counters_and_info_controls(self):
        for status, suffix in (("LONG", "Long"), ("HOLD", "Hold"), ("EXIT", "Exit")):
            self.assertIn(f'id="strategyACount{suffix}"', HTML)
            self.assertIn(f'id="strategyA{status.title()}"', HTML)
        self.assertNotIn("strategy-a-summary", HTML)
        self.assertNotIn("strategyASummary", HTML)

    def test_verified_statistics_removed_and_closed_candle_timestamp_remains(self):
        self.assertNotIn('<div class="strategy-a-honesty">', HTML)
        self.assertNotIn("ПЕРЕВІРЕНА СТАТИСТИКА", HTML)
        self.assertIn('id="strategyAUpdated"', HTML)
        self.assertIn("Останнє закриття, за яким розраховано стани", HTML)

    def test_exactly_one_inline_script_and_empty_external_bodies(self):
        tags = re.findall(r"<script([^>]*)>(.*?)</script>", HTML, re.IGNORECASE | re.DOTALL)
        inline = [(attrs, body) for attrs, body in tags if not re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        external = [(attrs, body) for attrs, body in tags if re.search(r"\bsrc\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1)
        self.assertTrue(external)
        self.assertTrue(all(not body.strip() for _, body in external))


if __name__ == "__main__":
    unittest.main()
