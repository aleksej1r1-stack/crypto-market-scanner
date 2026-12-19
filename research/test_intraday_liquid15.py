import unittest
import numpy as np
from research.intraday_liquid15 import sma, atr, daily_filter, supertrend
class Task030Tests(unittest.TestCase):
 def test_sma(self):
  x=sma(np.array([1.,2.,3.,4.]),3);self.assertTrue(np.isnan(x[:2]).all());np.testing.assert_allclose(x[2:],[2.,3.])
 def test_atr(self):
  h=np.array([11.,12.,13.,14.]);l=np.array([9.,10.,11.,12.]);c=np.array([10.,11.,12.,13.]);x=atr(h,l,c,3);self.assertTrue(np.isnan(x[:2]).all());self.assertAlmostEqual(x[2],2.);self.assertAlmostEqual(x[3],2.)
 def test_daily_filter_requires_200_closed_days(self):
  d={"close_time":np.arange(1,205)*10,"close":np.arange(1,205,dtype=float)};h={"close_time":np.array([1999,2000,2009,2010,2040])};x=daily_filter(h,d);self.assertTrue(np.isnan(x[:1]).all());self.assertAlmostEqual(x[1],100.5)
 def test_supertrend_shape(self):
  h=np.linspace(11,30,50);l=h-2;c=h-1;d,line=supertrend(h,l,c);self.assertEqual(len(d),50);self.assertEqual(len(line),50);self.assertTrue(np.isfinite(line[9:]).all())
 def test_supertrend_changes_direction_on_reversal(self):
  np.random.seed(0);steps=np.r_[np.ones(100)*.3,np.ones(100)*-.3,np.ones(100)*.4,np.ones(100)*-.4];c=100+np.cumsum(steps+np.random.normal(0,.15,400));d,_=supertrend(c+1,c-1,c);self.assertIn(-1,d);self.assertIn(1,d)
if __name__=="__main__":unittest.main()
