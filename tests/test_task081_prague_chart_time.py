from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")


class Task081PragueChartTimeTests(unittest.TestCase):
    def test_chart_axis_crosshair_and_all_indicator_panels_use_prague_time(self):
        self.assertIn("localization:{locale:'uk-UA',timeFormatter:formatPragueChartTime}", HTML)
        self.assertIn("tickMarkFormatter:formatPragueChartTime", HTML)
        self.assertIn("function formatPragueChartTime(time)", HTML)
        self.assertIn("const date=formatPragueChartTime(Number(time))", HTML)

    def test_prague_formatter_handles_summer_and_winter_dst_without_fixed_offset(self):
        start = HTML.index("function chartTimeToDate(")
        end = HTML.index("function chartOptions(", start)
        helpers = HTML[start:end]
        script = r"""
const source=require('fs').readFileSync(0,'utf8');
const format=new Function(source+';return formatPragueChartTime')();
const cases=[
  [Date.parse('2026-10-21T13:00:00Z')/1000,'21. 10. 2026, 15:00'],
  [Date.parse('2026-10-22T01:30:00Z')/1000,'22. 10. 2026, 03:30'],
  [Date.parse('2026-09-26T20:00:00Z')/1000,'26. 09. 2026, 22:00'],
  [Date.parse('2026-09-28T08:00:00Z')/1000,'28. 09. 2026, 10:00'],
  [Date.parse('2026-01-15T12:00:00Z')/1000,'15. 01. 2026, 13:00'],
  [Date.parse('2026-07-15T12:00:00Z')/1000,'15. 07. 2026, 14:00']
];
for(const [stamp,expected] of cases){
 const actual=format(stamp);
 if(actual!==expected)throw Error(expected+' expected, got '+actual);
}
console.log('6 Europe/Prague timestamps verified across winter and summer');
"""
        result = subprocess.run(["node", "-e", script], input=helpers, text=True, capture_output=True, check=True)
        self.assertIn("6 Europe/Prague timestamps verified", result.stdout)

    def test_candle_detail_already_uses_same_timezone_and_no_fixed_hour_offset_is_added(self):
        start = HTML.index("function showCandleInfo(")
        end = HTML.index("function setCandleMetaFromKlines", start)
        self.assertIn("timeZone:'Europe/Prague'", HTML[start:end])
        self.assertNotIn("getTimezoneOffset", HTML)
        self.assertNotIn("setUTCHours", HTML)


if __name__ == "__main__":
    unittest.main()
