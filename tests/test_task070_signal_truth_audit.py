from pathlib import Path
import csv
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "index.html").read_text(encoding="utf-8")
REPORT = (ROOT / "research/SIGNAL_TRUTH_AUDIT_070.md").read_text(encoding="utf-8")


class Task070SignalTruthAuditTests(unittest.TestCase):
    def test_strategy_timeframe_mapping_is_exact(self):
        self.assertIn("classic_4h:'4h'", HTML)
        self.assertIn("swing:'1d'", HTML)
        self.assertIn("scalping:'30m'", HTML)

    def test_markers_are_gated_by_active_strategy_and_loaded_interval(self):
        self.assertIn("if(!strategySignalTimeframeMatches(state.activeStrategyId,interval))return []", HTML)
        self.assertIn("if(!timeframeMatches){state.chartSignalMarkers=[];state.chartSignalDetails=[];}", HTML)
        self.assertIn("setMarkers(showSignals&&timeframeMatches?(state.chartSignalMarkers||[]):[])", HTML)

    def test_selection_applies_native_interval(self):
        self.assertIn("state.activeStrategyId=selected.id;setStrategyChartInterval(selected.id)", HTML)

    def test_single_inline_application_script(self):
        tags = re.findall(r"<script\\b([^>]*)>", HTML, re.I)
        self.assertEqual(sum(not re.search(r"\\bsrc=", tag, re.I) for tag in tags), 1)

    def test_report_contains_complete_zero_discrepancy_audit_totals(self):
        for evidence in (
            "2,050 / 2,050",
            "Missing published events | **0**",
            "Unexpected recalculated events | **0**",
            "Price mismatches | **0**",
            "Timestamp / closed-candle mismatches | **0**",
            "HOLD published / recalculated / mismatches | **0 / 0 / 0**",
            "Final status mismatches | **0**",
        ):
            self.assertIn(evidence, REPORT)


if __name__ == "__main__":
    unittest.main()
