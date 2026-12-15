import unittest
from scalping_donchian import calculate_scalping_state

HOUR = 60 * 60 * 1000
HALF = HOUR // 2

def bar(stamp, close=100.0, high=101.0, low=99.0):
    return {"open_time": stamp-HALF+1, "close_time": stamp, "open": close,
            "close": close, "high": high, "low": low, "volume": 10.0}

def four_hour(count=200):
    return [{"close_time": (i+1)*4*HOUR-1, "close": 100.0,
             "high": 101.0, "low": 99.0} for i in range(count)]

def flat(count=60):
    return [bar(200*4*HOUR+(i+1)*HALF-1) for i in range(count)]

class ScalpingDonchianTests(unittest.TestCase):
    def test_requires_200_closed_four_hour_bars(self):
        result=calculate_scalping_state(flat(),four_hour(199),now_ms=10_000_000_000)
        self.assertFalse(result["available"])
        self.assertEqual(result["status"],"NEUTRAL")

    def test_long_requires_prior_55_high_and_closed_4h_sma200(self):
        rows=flat(56); rows[-1]=bar(rows[-1]["close_time"],102,103,101)
        result=calculate_scalping_state(rows,four_hour(),now_ms=10_000_000_000,current_price=102.5)
        self.assertEqual(result["status"],"LONG")
        self.assertEqual(result["signal_price"],102)
        self.assertEqual(result["current_price"],102.5)
        self.assertEqual(result["breakout_level"],101)

    def test_hold_keeps_entry_close_as_signal_price(self):
        rows=flat(56); rows[-1]=bar(rows[-1]["close_time"],102,103,101)
        rows.append(bar(rows[-1]["close_time"]+HALF,102,103,101.5))
        result=calculate_scalping_state(rows,four_hour(),now_ms=10_000_000_000)
        self.assertEqual(result["status"],"HOLD")
        self.assertEqual(result["signal_price"],102)
        self.assertEqual(result["signal_type"],"LONG")

    def test_exit_uses_previous_20_lows(self):
        rows=flat(56); rows[-1]=bar(rows[-1]["close_time"],102,103,101)
        for _ in range(20):
            rows.append(bar(rows[-1]["close_time"]+HALF,101,102,100.5))
        rows.append(bar(rows[-1]["close_time"]+HALF,100,101,90))
        result=calculate_scalping_state(rows,four_hour(),now_ms=10_000_000_000)
        self.assertEqual(result["status"],"EXIT")
        self.assertEqual(result["signal_price"],100)
        self.assertEqual(result["exit_level"],100.5)

    def test_unclosed_30m_bar_is_ignored(self):
        rows=flat(56); rows[-1]=bar(rows[-1]["close_time"],102,103,101)
        future=bar(rows[-1]["close_time"]+HALF,110,111,109)
        result=calculate_scalping_state(rows+[future],four_hour(),now_ms=rows[-1]["close_time"])
        self.assertEqual(result["status"],"LONG")
        self.assertEqual(result["last_closed_at"],rows[-1]["close_time"])

    def test_chart_payload_has_precomputed_channels(self):
        result=calculate_scalping_state(flat(60),four_hour(),now_ms=10_000_000_000)
        self.assertEqual(len(result["chart_candles"]),60)
        self.assertIn("donchian55_high",result["chart_candles"][-1])
        self.assertIn("donchian20_low",result["chart_candles"][-1])

if __name__=="__main__":
    unittest.main()
