import re
import unittest
from pathlib import Path


HTML = Path("index.html").read_text(encoding="utf-8")


class RemoveStrategyAHeadingTests(unittest.TestCase):
    def test_strategy_name_and_subtitle_are_removed_from_visible_header(self):
        board = HTML.split('<section id="strategyABoard"', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("<h2>Стратегія A</h2>", board)
        self.assertNotIn("СЕРЕДНЬОСТРОКОВА СИСТЕМА", board)
        self.assertIn('aria-label="Сигнали 4H"', board)

    def test_4h_signal_caption_and_server_calculated_marker_remain(self):
        self.assertIn("Сигнали 4H · лише закриті свічки", HTML)
        self.assertIn('<span class="strategy-a-live">SERVER CALCULATED</span>', HTML)

    def test_long_hold_exit_groups_keep_single_counters_and_info_controls(self):
        for status, suffix in (("LONG", "Long"), ("HOLD", "Hold"), ("EXIT", "Exit")):
            self.assertRegex(
                HTML,
                rf'<h3><span class="strategy-a-group-title">{status} '
                rf'<small class="strategy-a-count" id="strategyACount{suffix}">· —</small></span>',
            )
            self.assertEqual(HTML.count(f'id="strategyACount{suffix}"'), 1)
        self.assertNotIn("strategy-a-summary", HTML)
        self.assertNotIn("strategyASummary", HTML)

    def test_verified_statistics_and_closed_candle_timestamp_remain(self):
        self.assertIn('<div class="strategy-a-honesty">', HTML)
        self.assertIn("ПЕРЕВІРЕНА СТАТИСТИКА", HTML)
        self.assertIn('id="strategyAUpdated"', HTML)
        self.assertIn("Останнє закриття 4H", HTML)

    def test_exactly_one_inline_script_and_empty_external_script_bodies(self):
        tags = re.findall(r"<script([^>]*)>(.*?)</script>", HTML, re.IGNORECASE | re.DOTALL)
        inline = [(attrs, body) for attrs, body in tags if "src=" not in attrs]
        external = [(attrs, body) for attrs, body in tags if "src=" in attrs]
        self.assertEqual(len(inline), 1)
        self.assertTrue(external)
        self.assertTrue(all(not body.strip() for _, body in external))


if __name__ == "__main__":
    unittest.main()
