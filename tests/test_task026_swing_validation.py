import unittest
from datetime import datetime, timezone

from research.swing_validation import (
    CANDIDATES, DAY, CAP, annual_returns, btc_hold, leader_assets,
    portfolio, prior_extreme, rsi, sma, validate, weekly_momentum_flags,
)

def row(t,o,c):
    return (t,o,max(o,c)+1,min(o,c)-1,c,10.0)

class Task026SwingValidationTests(unittest.TestCase):
    def test_only_two_frozen_task025_swing_candidates(self):
        self.assertEqual([x[0] for x in CANDIDATES], ["SW-DON55", "SW-WMOM4"])

    def test_sma_warmup_and_values(self):
        self.assertEqual(sma([1.0,2.0,3.0],2),[None,1.5,2.5])

    def test_donchian_prior_extreme_excludes_current_candle(self):
        self.assertEqual(prior_extreme([10.0,11.0,12.0,100.0],3,"max"),[None,None,None,12.0])

    def test_weekly_momentum_only_uses_sunday_utc_daily_bars(self):
        start=int(datetime(2021,1,1,tzinfo=timezone.utc).timestamp()*1000)
        rows=[row(start+i*DAY,100,100) for i in range(10)]
        indices=weekly_momentum_flags(rows)
        weekdays={datetime.fromtimestamp(rows[i][0]/1000,timezone.utc).weekday() for i in indices}
        self.assertEqual(weekdays,{6})

    def test_rsi_is_bounded(self):
        values=rsi([100,101,99,102,100,103,101,104,102,105,103,106,104,107,105,108],14)
        self.assertIsNone(values[0])
        self.assertTrue(all(x is None or 0 <= x <= 100 for x in values))

    def test_validation_rejects_internal_gap_without_filling(self):
        with self.assertRaises(RuntimeError):
            validate([row(0,100,100),row(2*DAY,100,100)],DAY,"synthetic")

    def test_portfolio_uses_next_open_and_charges_both_sides(self):
        data={"BTC":[row(0,100,100),row(DAY,110,120),row(2*DAY,130,130)]}
        sig={"BTC":([True,False,False],[False,True,False])}
        result=portfolio(data,sig,0,3*DAY,DAY,5)
        self.assertEqual(result["trades"],1)
        self.assertGreater(result["return_pct"],0)
        self.assertGreater(result["fees_usdt"],0)
        self.assertGreater(result["slippage_usdt"],0)

    def test_leader_selection_is_ranked_by_net_contribution(self):
        m={"asset_net_pnl":{"BTC":10.0,"ETH":30.0,"SOL":20.0,"X":-5.0}}
        leaders,ranked=leader_assets(m)
        self.assertEqual(leaders,["ETH","SOL","BTC"])

    def test_yearly_returns_are_from_continuous_equity_curve(self):
        start=int(datetime(2021,1,1,tzinfo=timezone.utc).timestamp()*1000)
        end=int(datetime(2023,1,1,tzinfo=timezone.utc).timestamp()*1000)
        curve=[(start+DAY,11000.0),(start+365*DAY,12000.0),
               (start+366*DAY,13200.0)]
        result=annual_returns(curve,start,end)
        self.assertAlmostEqual(result["2021"],10.0)
        self.assertAlmostEqual(result["2022"],20.0)

    def test_btc_buy_hold_uses_same_two_sided_costs(self):
        data=[row(0,100,100),row(DAY,110,120)]
        result=btc_hold(data,0,2*DAY,5)
        self.assertIsNotNone(result)
        self.assertGreater(result["return_pct"],0)

if __name__=="__main__":
    unittest.main()
