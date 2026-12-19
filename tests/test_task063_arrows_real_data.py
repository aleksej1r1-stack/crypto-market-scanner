from datetime import datetime
import base64
import gzip
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
FIXTURE_B64 = (ROOT / "tests/fixtures/arrows-real-data-fixture.json.gz.b64").read_text(encoding="ascii")
FIXTURE = json.loads(gzip.decompress(base64.b64decode(FIXTURE_B64)))
EXPECTED_TOTALS = {"strategyA": 552, "swing": 208, "scalping": 1296}
SAMPLE_MARKERS = {"strategyA": 30, "swing": 30, "scalping": 6}


def js_function(source, name):
    start = source.index(f"function {name}(")
    opening = source.index("{", start)
    depth = 0
    quote = None
    escaped = False
    for index in range(opening, len(source)):
        char = source[index]
        if quote:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start:index + 1]
    raise AssertionError(f"Unclosed JavaScript function: {name}")


class Task063ArrowsRealDataTests(unittest.TestCase):
    def test_published_snapshot_summary_and_real_signal_event_shapes(self):
        self.assertEqual(FIXTURE["snapshot"]["generatedAt"], "2026-12-17T20:02:24.563991+00:00")
        for strategy, expected in EXPECTED_TOTALS.items():
            summary = FIXTURE["summary"][strategy]
            self.assertEqual(summary["event_count"], expected, strategy)
            self.assertEqual(summary["long_count"], summary["exit_count"], strategy)
            self.assertEqual(summary["long_count"] + summary["exit_count"], expected)
            states = FIXTURE["strategies"][strategy]["states"]
            self.assertTrue(states)
            for symbol, item in states.items():
                self.assertEqual(item["symbol"], symbol)
                self.assertIsInstance(item["signal_history"], list)
                self.assertLessEqual(len(item["signal_history"]), 2)
                for event in item["signal_history"]:
                    self.assertIn(event["side"], {"LONG", "EXIT"})
                    self.assertIsInstance(event["price"], (int, float))
                    self.assertGreater(event["price"], 0)
                    self.assertIsNotNone(datetime.fromisoformat(event["time"]))

    def test_real_signal_history_maps_to_chart_markers_for_all_three_strategies(self):
        marker_builder = js_function(HTML, "buildStrategySignalMarkers")
        matcher = js_function(HTML, "strategySignalTimeframeMatches")
        node_script = r'''const fs=require('fs');
const compressed=Buffer.from(fs.readFileSync(process.argv[1],'utf8'),'base64');
const fixture=JSON.parse(require('zlib').gunzipSync(compressed).toString('utf8'));
const [buildSource,matchSource]=fs.readFileSync(0,'utf8').split('MATCHER_SEPARATOR_066');
const matcher=new Function('return ('+matchSource+')')();
const builder=new Function('state','fmtPrice','strategySignalTimeframeMatches','return ('+buildSource+')');
const configs={strategyA:['classic_4h','4h',14400],swing:['swing','1d',86400],scalping:['scalping','30m',1800]};
for(const [key,[id,interval,seconds]] of Object.entries(configs)){
 const states=fixture.strategies[key].states;
 const state={activeStrategyId:id,strategyA:fixture.strategies.strategyA,swing:fixture.strategies.swing,scalping:fixture.strategies.scalping};
 let count=0;
 for(const [symbol,item] of Object.entries(states)){
  const opens=[...new Set(item.signal_history.map(e=>Math.floor(Date.parse(e.time)/1000/seconds)*seconds))].sort((a,b)=>a-b);
  const candles=opens.map(time=>({time,close:1}));
  const markers=builder(state,()=> 'price',matcher)(symbol,candles,interval);
  if(markers.length!==item.signal_history.length)throw Error(key+'/'+symbol+': expected '+item.signal_history.length+' markers, got '+markers.length);
  count+=markers.length;
 }
 console.log(key+':'+count);
}'''
        result = subprocess.run(
            ["node", "-e", node_script, str(ROOT / "tests/fixtures/arrows-real-data-fixture.json.gz.b64")],
            input=marker_builder + 'MATCHER_SEPARATOR_066' + matcher,
            text=True,
            capture_output=True,
            check=True,
        )
        counts = dict(line.split(":") for line in result.stdout.strip().splitlines())
        self.assertEqual({key: int(value) for key, value in counts.items()}, SAMPLE_MARKERS)

    def test_real_first_1000_bar_window_counts_are_documented(self):
        expected = {"strategyA": 74, "swing": 125, "scalping": 0}
        for strategy, count in expected.items():
            self.assertEqual(FIXTURE["summary"][strategy]["first_1000_bar_window_events"], count)

    def test_scanner_refresh_rebuilds_markers_even_if_catalog_changed_interval(self):
        refresh = js_function(HTML, "refresh")
        self.assertIn("rebuildActiveChartMarkers()", refresh)
        self.assertNotIn("state.chartLoadedInterval===state.chartInterval", refresh)
        rebuild = js_function(HTML, "rebuildActiveChartMarkers")
        self.assertIn("state.chartCoin!==state.selected", rebuild)
        self.assertIn("applyChartMarkers()", rebuild)

    def test_catalog_completion_restarts_chart_after_setting_strategy_timeframe(self):
        start = HTML.index("async function loadStrategyCatalog()")
        end = HTML.index("\nlet soundEnabled", start)
        body = HTML[start:end]
        self.assertIn("applyStrategyCatalog(await response.json())", body)
        self.assertIn("drawChart();", body)

    def test_older_history_rebuilds_the_same_active_strategy_markers(self):
        body = js_function(HTML, "updateChartSeriesForHistory")
        self.assertIn("rebuildActiveChartMarkers()", body)

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_hold_is_added_once_and_signal_toggle_remains_the_only_visibility_switch(self):
        marker = js_function(HTML, "buildStrategySignalMarkers")
        self.assertEqual(marker.count("addMarker('HOLD'"), 1)
        apply = js_function(HTML, "applyChartMarkers")
        self.assertIn("setMarkers(showSignals&&timeframeMatches?(state.chartSignalMarkers||[]):[])", apply)
        self.assertIn("strategySignals", apply)

    def test_three_chart_modes_and_single_inline_script_are_preserved(self):
        self.assertEqual(HTML.count("state.chartSignalMarkers=buildStrategySignalMarkers(coin,candles,interval)"), 3)
        import re
        tags = re.findall(r'<script\b([^>]*)>', HTML, re.I)
        self.assertEqual(sum(not re.search(r'\bsrc=', tag, re.I) for tag in tags), 1)

    def test_report_records_verified_pull_request_and_actions_success(self):
        report = (ROOT / "research/ARROWS_REAL_DATA_063_REPORT.md").read_text(encoding="utf-8")
        self.assertIn("PR: #118 (open, not merged)", report)
        self.assertIn("d1521f65d9559ae09abb779feaf41ff36a43d094", report)
        self.assertIn("SUCCESS", report)
        self.assertIn("50148235919", report)


if __name__ == "__main__":
    unittest.main()
