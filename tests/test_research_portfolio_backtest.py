import unittest

from research.portfolio_backtest import pro_rata_allocation


class SharedCapitalAllocationTests(unittest.TestCase):
    def test_target_size_when_cash_is_sufficient(self):
        self.assertEqual(pro_rata_allocation(10_000, 10_000, 10, 2), 1_000)

    def test_simultaneous_signals_split_available_cash_equally(self):
        allocation = pro_rata_allocation(1_200, 10_000, 10, 4)
        self.assertEqual(allocation, 300)
        self.assertLessEqual(allocation * 4, 1_200)

    def test_no_leverage_when_cash_is_insufficient(self):
        allocation = pro_rata_allocation(500, 10_000, 10, 3)
        self.assertAlmostEqual(allocation, 500 / 3)
        self.assertLessEqual(allocation * 3, 500)

    def test_zero_cash_or_no_signals_produces_no_allocation(self):
        self.assertEqual(pro_rata_allocation(0, 10_000, 10, 2), 0)
        self.assertEqual(pro_rata_allocation(500, 10_000, 10, 0), 0)

    def test_invalid_nonpositive_parameters_produce_no_allocation(self):
        self.assertEqual(pro_rata_allocation(500, 0, 10, 2), 0)
        self.assertEqual(pro_rata_allocation(500, 10_000, 0, 2), 0)


if __name__ == "__main__":
    unittest.main()
