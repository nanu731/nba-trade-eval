import unittest

import numpy as np
import pandas as pd

from box_prior import SCALES, opening, profiles


class BoxPrior(unittest.TestCase):
    def setUp(self):
        # Two players, with two separate opportunities on the second date.
        self.history = pd.DataFrame([
            dict({k: 0. for k in SCALES}, pid=pid, date=date, minutes=36., pts=pts)
            for date in ['2023-01-01', '2023-01-02', '2023-01-02']
            for pid, pts in [(1, 30.), (2, 10.)]
        ])
        self.cut = '2023-01-03'

    def test_simultaneous_and_future_games_excluded(self):
        a, before = profiles(self.history, self.cut)
        self.history.loc[2, 'pts'] += 30
        b, after = profiles(self.history, self.cut)
        np.testing.assert_array_equal(a, b)
        np.testing.assert_array_equal(a[:2], 0.)
        self.assertGreater(after.at[1, 'pts'], before.at[1, 'pts'])

    def test_magnitude_and_row_alignment(self):
        rows = self.history.iloc[::-1]
        game, _ = profiles(rows, self.cut)
        weight = 2 ** (-1 / 365.25)
        first = 36 * 10 * weight / (400 + 36 * weight) / 6 / np.sqrt(10)
        np.testing.assert_allclose(game[:, 0], [-first, first, -first, first, 0., 0.])
        np.testing.assert_array_equal(game[:, 1:], 0.)

    def test_profiles_match_next_game_before_tipoff(self):
        game, _ = profiles(self.history, self.cut)
        _, latest = profiles(self.history.iloc[:2], '2023-01-02')
        np.testing.assert_allclose(game[2:4], latest.loc[[1, 2]])

    def test_cutoff_and_development_only(self):
        with self.assertRaises(ValueError):
            profiles(self.history, '2023-01-02')
        with self.assertRaises(ValueError):
            opening(2025)
