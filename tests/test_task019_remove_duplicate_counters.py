import re
import unittest
from pathlib import Path


HTML = Path("index.html").read_text(encoding="utf-8")


class RemoveDuplicateStrategyACountersTests(unittest.TestCase):
    def test_duplicate_summary_strip_is_removed(self):
        self.assertNotIn("strategy-a-summary", HTML)
        self.assertNotIn("strategyASummary", HTML)

    def test_each_strategy_group_heading_owns_its_counter(self):
        for status, suffix in (("LONG", "Long"), ("HOLD", "Hold"), ("EXIT", "Exit")):
            self.assertRegex(
                HTML,
                rf'<h3><span class="strategy-a-group-title">{status} '
                rf'<small class="strategy-a-count" id="strategyACount{suffix}">· —</small></span>',
            )

    def test_group_cards_and_info_explanations_remain(self):
        for status, suffix in (("long", "Long"), ("hold", "Hold"), ("exit", "Exit")):
            self.assertIn(f'class="strategy-a-group {status}"', HTML)
            self.assertIn(f'data-strategy-a-info="{status}"', HTML)
            self.assertIn(f'id="strategyAInfo{suffix}"', HTML)
        self.assertIn('id="strategyALong"', HTML)
        self.assertIn('id="strategyAHold"', HTML)
        self.assertIn('id="strategyAExit"', HTML)

    def test_verified_statistics_block_is_preserved(self):
        self.assertIn('<div class="strategy-a-honesty">', HTML)
        self.assertIn("ПЕРЕВІРЕНА СТАТИСТИКА", HTML)

    def test_existing_server_state_count_is_rendered_in_group_heading(self):
        self.assertIn("item&&item.available===true&&item.status===status", HTML)
        self.assertIn("counter.textContent='· '+String(count)", HTML)
        self.assertNotIn("calculate_strategy_a_state", HTML)
        self.assertNotIn("strategyAEntryCondition", HTML)
        self.assertNotIn("strategyAExitCondition", HTML)

    def test_one_inline_script_and_empty_external_script_bodies(self):
        tags = re.findall(r"<script\\b([^>]*)>([\\s\\S]*?)</script>", HTML, re.IGNORECASE)
        inline = [(attrs, body) for attrs, body in tags if not re.search(r"\\bsrc\\s*=", attrs, re.IGNORECASE)]
        external = [(attrs, body) for attrs, body in tags if re.search(r"\\bsrc\\s*=", attrs, re.IGNORECASE)]
        self.assertEqual(len(inline), 1)
        self.assertTrue(external)
        self.assertTrue(all(not body.strip() for _, body in external))


if __name__ == "__main__":
    unittest.main()
