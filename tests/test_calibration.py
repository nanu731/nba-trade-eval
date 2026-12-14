"""Development-only checks for calibration.py."""
import unittest

import numpy as np
import pandas as pd

import calibration as cal


class IntervalChecks(unittest.TestCase):
    def test_quantile_ranks(self):
        self.assertEqual(cal.radius(range(-1,-31,-1)),25)
        self.assertEqual(cal.radius(range(60,0,-1)),49)
        for bad in ([], [1,2], [1,2,3,4,np.inf]):
            with self.assertRaises(ValueError):
                cal.radius(bad)

    def test_two_sided_scoring(self):
        for y in (-1,0,1):
            self.assertEqual(cal.interval_metrics(y,-1,1),(1,2))
        for y in (-3,3):
            self.assertEqual(cal.interval_metrics(y,-1,1),(0,22))
        with self.assertRaises(ValueError):
            cal.interval_metrics(0,3,-1)


class ReplayChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.panel = pd.read_parquet(cal.PANEL, filters=[('season','>=',2021),('season','<=',2024)])
        cls.rows = cal.evaluate(cls.panel)

    def test_unexpected_year_or_feature(self):
        with self.assertRaises(ValueError):
            cal.evaluate(pd.DataFrame({'season':[2021,2022,2023,2024,2025]}))
        with self.assertRaises(ValueError):
            cal.opening(self.panel[self.panel.season < 2024],
                        self.panel[self.panel.season == 2024],2024)

    def test_later_outcomes_cannot_change_same_or_earlier_predictions(self):
        changed = self.panel.copy()
        changed.loc[changed.season == 2024,'score'] += 12
        replay = cal.evaluate(changed)
        self.assertFalse(self.rows.actual.equals(replay.actual))
        for column in ('prediction','low','high'):
            pd.testing.assert_series_equal(self.rows[column],replay[column])

    def test_reconstruct_from_prior_rows(self):
        self.assertEqual(len(self.rows),180)
        for model in cal.MODELS:
            rows = self.rows[self.rows.model == model]
            self.assertTrue(rows.loc[rows.year == 2022, 'covered'].isna().all())
            for year, rank in ((2023,25),(2024,49)):
                past = rows[rows.year < year]
                future = rows[rows.year == year]
                q = sorted(abs(past.actual - past.prediction))[rank-1]
                self.assertTrue(future.n_prior.eq(len(past)).all())
                np.testing.assert_allclose(future.high - future.low, 2*q)
                np.testing.assert_array_equal((abs(future.error) <= q).astype(int),future.covered)
        self.assertEqual(len(cal.summarize(self.rows)['rows']),6)


if __name__=='__main__':
    unittest.main()
