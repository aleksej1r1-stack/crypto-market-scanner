from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")

class Task087ChartSettingsVisibilityTests(unittest.TestCase):
    def test_settings_button_is_not_inside_hidden_chart_controls(self):
        start = HTML.index('<div class="chart-controls">')
        end = HTML.index("</div>", start)
        controls = HTML[start:end]
        self.assertNotIn('id="chartSettingsToggle"', controls)
        self.assertIn(".chart-controls{display:none!important}", HTML)

    def test_settings_button_is_next_to_indicator_button(self):
        start = HTML.index('<div class="chart-action-buttons">')
        end = HTML.index("</div>", start)
        actions = HTML[start:end]
        self.assertLess(actions.index('id="indicatorMenuToggle"'), actions.index('id="chartSettingsToggle"'))
        self.assertIn(".chart-action-buttons{display:flex", HTML)
        self.assertIn("flex-wrap:wrap", HTML)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_existing_settings_panel_toggle_and_transition_remain(self):
        self.assertIn('id="chartSettingsPanel"', HTML)
        self.assertIn("function openChartSettings()", HTML)
        self.assertIn("function closeChartSettings()", HTML)
        self.assertIn("transition:opacity .24s ease,transform .24s ease", HTML)
        self.assertIn("chartSettingsToggle').addEventListener('click'", HTML)

    def test_exactly_one_inline_application_script(self):
        inline = re.findall(r"<script(?![^>]*src=)[^>]*>", HTML, flags=re.I)
        self.assertEqual(len(inline), 1)
        self.assertEqual(HTML.count("</script>"), 2)

if __name__ == "__main__":
    unittest.main()
