import unittest
import pandas as pd
from adjusted import restore


class PriorRecordTests(unittest.TestCase):
    def setUp(self):
        self.mapping={8:'NY'}
        self.prior=pd.DataFrame([dict(pid=2,name='Sample',season=2022,minutes=41,date='2023-01-14')])
        self.events=pd.DataFrame([dict(pid=2,name='Sample',team='NY',date='2024-02-01',
                                       url='https://example.org',note='test fixture')])

    def test_restore(self):
        self.assertEqual(restore(self.mapping,self.prior,self.events),{8:'NY',2:'NY'})
        self.assertEqual(self.mapping,{8:'NY'})

    def test_reject(self):
        for bad in [dict(pid=8),dict(team='ERR'),dict(date='2024-02-07'),dict(name='Other'),dict(url='')]:
            with self.assertRaises(ValueError):
                restore(self.mapping,self.prior,self.events.assign(**bad))
        for bad in [dict(minutes=0),dict(season=2023),dict(date='2024-02-08')]:
            with self.assertRaises(ValueError):
                restore(self.mapping,self.prior.assign(**bad),self.events)
