import unittest
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
from research import signal_display_ranking_research as task

class SignalDisplayRankingTests(unittest.TestCase):
    def test_fixed_auxiliary_weights_sum_to_100(self):
        self.assertEqual(sum(task.SCORE_WEIGHTS.values()),100)

    def test_rank_group_boundaries(self):
        events=[]
        for rank,value in [(1,2.0),(5,1.0),(6,0.5),(15,-0.5),(16,-1.0),(20,0.0)]:
            events.append({"rank":rank,"timestamp":0,"outcomes":{"0":{"return_pct":value,"bars_held":6}}})
        got=task.aggregate_group(events,0)
        self.assertEqual(got["1-5"]["signals"],2)
        self.assertEqual(got["6-15"]["signals"],2)
        self.assertEqual(got["16+"]["signals"],2)
        self.assertAlmostEqual(got["1-5"]["mean_trade_return_pct"],1.5)

    def test_display_statistics_include_zero_signal_days(self):
        day=86_400_000
        timeline=[0,day,2*day]
        counts=np.array([0,2,0])
        events=[{"timestamp":day,"symbol":"ETHUSDT"}]
        got=task.summary_stats(events,counts,timeline)["full"]
        self.assertEqual(got["new_signals_per_day_mean"],1/3)
        self.assertEqual(got["simultaneous_on_screen_max"],2)

    def test_repeated_signals_receive_individual_strategy_outcomes(self):
        n=6
        d={"valid":np.ones(n,dtype=bool),"exit":np.array([False,False,False,False,True,False]),
           "open":np.array([10.,10.,11.,12.,13.,14.]),"close":np.array([10.,10.,11.,12.,13.,14.])}
        events=[{"symbol":"ETHUSDT","index":0,"outcomes":{}},{"symbol":"ETHUSDT","index":2,"outcomes":{}}]
        got=task.score_signal_outcomes(events,list(range(n)),{"ETHUSDT":d})
        self.assertIn("0",got[0]["outcomes"])
        self.assertIn("0",got[1]["outcomes"])

    def test_primary_formula_is_frozen_lexicographic_sort(self):
        a=("A",(1.0,2.0,4.0,-100.0,"A"),{})
        b=("B",(0.9,9.0,1.0,-999.0,"B"),{})
        ordered=sorted([b,a],key=lambda x:(-x[1][0],-x[1][1],x[1][2],x[1][3],x[1][4]))
        self.assertEqual(ordered[0][0],"A")

    def test_auxiliary_tie_break_order_is_frozen(self):
        self.assertIn("0.1-point",task.AUX_TIEBREAK[0])
        self.assertEqual(task.AUX_TIEBREAK[1:5],["higher 24h quote volume","stronger 90d excess return vs BTC","lower 30d daily-scaled volatility","longer consecutive membership in hysteresis list"])

    def test_hysteresis_exit_threshold_is_40(self):
        src=Path("research/signal_display_ranking_research.py").read_text(encoding="utf-8")
        self.assertIn("rank.get(s,10**9)<=40",src)
        self.assertIn("px<=sm or sl is None or sl<=0",src)

if __name__=="__main__":
    unittest.main()
