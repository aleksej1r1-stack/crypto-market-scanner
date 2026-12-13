import unittest
from types import SimpleNamespace

from research.sma200_btc_regime_filter_14_assets import align_btc_flags


def bars(*timestamps):
    return [SimpleNamespace(timestamp=t) for t in timestamps]


class BTCRegimeTimestampAlignmentTests(unittest.TestCase):
    def test_asset_history_starting_later_uses_matching_btc_timestamp(self):
        btc_times = [0, 14_400_000, 28_800_000, 43_200_000]
        btc_flags = [False, True, False, True]
        self.assertEqual(
            align_btc_flags(bars(28_800_000, 43_200_000), btc_times, btc_flags),
            [False, True],
        )

    def test_uses_latest_closed_btc_candle_when_between_timestamps(self):
        btc_times = [0, 14_400_000, 28_800_000]
        btc_flags = [False, True, False]
        self.assertEqual(
            align_btc_flags(bars(21_600_000, 36_000_000), btc_times, btc_flags),
            [True, False],
        )

    def test_exact_timestamp_uses_same_btc_candle(self):
        self.assertEqual(
            align_btc_flags(bars(14_400_000), [0, 14_400_000], [False, True]),
            [True],
        )

    def test_before_first_btc_candle_is_false(self):
        self.assertEqual(align_btc_flags(bars(0), [14_400_000], [True]), [False])

    def test_mismatched_btc_arrays_raise(self):
        with self.assertRaises(ValueError):
            align_btc_flags(bars(0), [0, 14_400_000], [True])


if __name__ == "__main__":
    unittest.main()
