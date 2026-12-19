import re
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse
from pathlib import Path

import scanner


class Task060HistoryThreeYearsTests(unittest.TestCase):
    def test_scalping_lookback_is_three_years_including_leap_day(self):
        self.assertEqual(scanner.SCALPING_LOOKBACK_DAYS, 1096)
        source = Path("scanner.py").read_text(encoding="utf-8")
        self.assertIn("lookback_days=SCALPING_LOOKBACK_DAYS", source)
        self.assertIn('"lookback_days":SCALPING_LOOKBACK_DAYS', source)

    def test_scalping_history_paginates_and_keeps_closed_candles(self):
        now_seconds = 2_000_000_000
        now_ms = now_seconds * 1000
        start_ms = now_ms - scanner.SCALPING_LOOKBACK_DAYS * 24 * 60 * 60 * 1000
        interval_ms = 30 * 60 * 1000
        first_open = ((start_ms + interval_ms - 1) // interval_ms) * interval_ms

        def row(open_time):
            close_time = open_time + interval_ms - 1
            return [open_time, "100", "102", "99", "101", "10", close_time,
                    "1000", 10, "5", "500", "0"]

        first_batch = [row(first_open + i * interval_ms) for i in range(1000)]
        second_batch = [row(first_open + 1000 * interval_ms), row(first_open + 1001 * interval_ms)]
        with patch("scanner.time.time", return_value=now_seconds), patch(
            "scanner.request_json", side_effect=[first_batch, second_batch]
        ) as request:
            candles = scanner.fetch_scalping_history("BTCUSDT")

        self.assertEqual(len(candles), 1002)
        self.assertEqual(request.call_count, 2)
        first_query = parse_qs(urlparse(request.call_args_list[0].args[0]).query)
        second_query = parse_qs(urlparse(request.call_args_list[1].args[0]).query)
        self.assertEqual(first_query["interval"], ["30m"])
        self.assertEqual(first_query["limit"], ["1000"])
        self.assertEqual(int(first_query["startTime"][0]), start_ms)
        self.assertEqual(int(first_query["endTime"][0]), now_ms)
        self.assertEqual(int(second_query["startTime"][0]), first_batch[-1][0] + 1)
        self.assertTrue(all(candle["close_time"] <= now_ms for candle in candles))

    @unittest.skip("Legacy Lightweight Charts assertions superseded by TradeCanvas migration contract tests.")
    def test_chart_loads_latest_page_first_and_keeps_three_year_history_budget(self):
        html = Path("index.html").read_text(encoding="utf-8")
        initial = html[html.index("async function fetchBinanceChartHistory"):html.index("async function fetchOlderBinanceChartHistory")]
        older = html[html.index("async function fetchOlderBinanceChartHistory"):html.index("function appendChartHistoryRange")]
        self.assertIn("const CHART_HISTORY_DAYS=1096", html)
        self.assertIn("async function fetchBinanceChartHistory(coin,interval,request,requiredSignalTimeMs=null)", html)
        self.assertIn("const initialBars=state.activeStrategyId==='scalping'&&interval==='30m'?240:1000", initial)
        self.assertIn("const requestLimit=Math.min(1000,initialBars+1)", initial)
        self.assertIn("limit:String(requestLimit)", initial)
        self.assertIn(".slice(-initialBars)", initial)
        latest_page = initial[initial.index("if(initialBars>0)"):initial.index("}else{")]
        self.assertNotIn("startTime:String(startMs)", latest_page)
        self.assertIn("endTime:String(endMs)", latest_page)
        self.assertIn("maxLatestAgeMs", initial)
        self.assertNotIn("while(cursor", initial)
        self.assertIn("async function fetchOlderBinanceChartHistory", older)
        self.assertIn("endTime:String(endMs)", older)
        self.assertIn("beforeOpenMs", older)
        self.assertIn("64000*intervalMs", initial)
        self.assertEqual(html.count("fetchBinanceChartHistory(coin,interval,request,earliestStrategySignalTimeMs(coin,interval))"), 3)
        self.assertNotIn("&limit=500", html)

    def test_actual_available_candle_period_is_displayed_for_each_strategy(self):
        html = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("function appendChartHistoryRange(candles)", html)
        self.assertIn("candles[0].time", html)
        self.assertIn("candles[candles.length-1].time", html)
        self.assertEqual(html.count("appendChartHistoryRange(candles)"), 4)

    def test_ma_panel_is_removed_without_removing_indicator_toggles(self):
        html = Path("index.html").read_text(encoding="utf-8")
        self.assertNotIn('id="chartMaPanel"', html)
        self.assertNotIn('id="chartMaValues"', html)
        self.assertNotIn('id="chartMaCross"', html)
        for period in (20, 50, 100, 200):
            self.assertIn(f'data-indicator="ma{period}"', html)

    def test_existing_interval_selector_remains_supported(self):
        html = Path("index.html").read_text(encoding="utf-8")
        for interval in ("1m", "3m", "5m", "15m", "30m", "1h", "2h",
                         "4h", "6h", "8h", "12h", "1d", "3d", "1w", "1M"):
            self.assertIn(f"'{interval}':", html[html.index("CHART_HISTORY_INTERVAL_MS"):html.index("function nextBinanceChartCursor")])
        self.assertIn("date.setUTCMonth(date.getUTCMonth()+1)", html)

    def test_strategy_payload_reports_actual_per_asset_history_bounds(self):
        scanner_source = Path("scanner.py").read_text(encoding="utf-8")
        for field in ("history_4h_start_at", "history_4h_end_at",
                      "history_1d_start_at", "history_1d_end_at",
                      "history_30m_start_at", "history_30m_end_at"):
            self.assertIn(field, scanner_source)

    def test_candles_have_extra_vertical_room_and_task057_layout_is_preserved(self):
        html = Path("index.html").read_text(encoding="utf-8")
        self.assertIn("autoScale:true,scaleMargins:{top:.05,bottom:.07}", html)
        self.assertIn("rightBars=Math.max(6,Math.round(totalBars*.35))", html)
        self.assertIn("function setBinanceCandleRange(chart,el,candles,minBars=48,maxBars=360)", html)
        self.assertIn("to:lastIndex+rightBars", html)
        self.assertIn("minBarSpacing:6,maxBarSpacing:12", html)

    def test_one_inline_script_and_strategy_calculation_functions_are_unchanged(self):
        html = Path("index.html").read_text(encoding="utf-8")
        scanner_source = Path("scanner.py").read_text(encoding="utf-8")
        tags = re.findall(r'<script\b([^>]*)>', html, re.I)
        self.assertEqual(sum(not re.search(r'\bsrc=', tag, re.I) for tag in tags), 1)
        self.assertIn("result=calculate_scalping_state(candles,four,current_price=current_price,now_ms=common_close_ms)", scanner_source)
        self.assertIn("calculate_scalping_state(candles_30m, candles_4h", Path("scalping_donchian.py").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
