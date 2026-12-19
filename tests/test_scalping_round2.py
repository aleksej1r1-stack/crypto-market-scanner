import unittest

from research.scalping_round2 import (
    CAPITAL, MAKER, TAKER, SLIP, build_signals, backtest, extremes, rsi_wilder, sma
)

class Task033Tests(unittest.TestCase):
    def test_sma_full_window_only(self):
        self.assertEqual(sma([1.0,2.0,3.0,4.0],3),[None,None,2.0,3.0])

    def test_donchian_excludes_current_bar(self):
        self.assertEqual(extremes([1.0,4.0,2.0,5.0],2,True),[None,None,4.0,4.0])
        self.assertEqual(extremes([4.0,1.0,3.0,2.0],2,False),[None,None,1.0,1.0])

    def test_rsi_wilder_warmup_and_bounds(self):
        values=[100.0+i for i in range(20)]
        result=rsi_wilder(values,14)
        self.assertIsNone(result[13])
        self.assertAlmostEqual(result[14],100.0)
        self.assertTrue(all(x is None or 0 <= x <= 100 for x in result))

    def test_all_candidate_signal_arrays_are_aligned(self):
        bars=[]
        for i in range(260):
            close=100+i*0.1
            bars.append({"timestamp":i*1_800_000,"open":close,"high":close+0.3,
                         "low":close-0.3,"close":close,"volume":1000.0+(i%5)*20})
        h4=[]
        for i in range(220):
            close=100+i*0.1
            h4.append({"timestamp":i*14_400_000,"open":close,"high":close+0.5,
                       "low":close-0.5,"close":close,"volume":10000.0})
        for strategy in ("volume_breakout_30m_ma50","donchian_55_20_30m_ma200",
                         "volume_breakout_30m_ma200_rsi50_70"):
            result=build_signals(bars,h4,"30m",strategy)
            self.assertEqual(len(result["entry"]),len(bars))
            self.assertEqual(len(result["exit"]),len(bars))
            self.assertTrue(all(type(x) is bool for x in result["entry"]+result["exit"]))

    def test_1h_control_uses_hourly_series(self):
        bars=[]
        for i in range(260):
            close=100+i*0.1
            bars.append({"timestamp":i*3_600_000,"open":close,"high":close+0.3,
                         "low":close-0.3,"close":close,"volume":1000.0})
        h4=[]
        for i in range(220):
            close=100+i*0.1
            h4.append({"timestamp":i*14_400_000,"open":close,"high":close+0.5,
                       "low":close-0.5,"close":close,"volume":10000.0})
        result=build_signals(bars,h4,"1h","volume_breakout_1h_control")
        self.assertEqual(len(result["entry"]),len(bars))

    def test_taker_and_maker_fee_scenarios_are_distinct(self):
        self.assertEqual(TAKER,0.001)
        self.assertEqual(MAKER,0.0002)
        self.assertEqual(SLIP,0.0005)

    def test_next_open_execution_and_fee_accounting(self):
        step=1_800_000
        bars=[{"timestamp":i*step,"open":p,"high":p+0.5,"low":p-0.5,
               "close":p,"volume":1000.0} for i,p in enumerate([100.0,100.0,102.0,101.0])]
        signals={"BTCUSDT":{"entry":[True,False,False,False],"exit":[False,True,False,False]}}
        result=backtest({"BTCUSDT":bars},signals,0,3*step,
                        "volume_breakout_30m_ma50",TAKER,"taker_0.10pct")
        trade=result["trades"][0]
        self.assertEqual(trade["entry_timestamp"],step)
        self.assertEqual(trade["exit_timestamp"],2*step)
        self.assertGreater(trade["fees"],0)
        self.assertGreater(trade["slippage_cost"],0)
        self.assertAlmostEqual(trade["net_pnl"],
            trade["gross_pnl"]-trade["slippage_cost"]-trade["fees"],places=9)
        self.assertEqual(result["trade_count"],1)

if __name__=="__main__":
    unittest.main()
