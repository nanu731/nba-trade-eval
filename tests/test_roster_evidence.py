"""Regression and failure checks for the separate pre-deadline sensitivity."""
import unittest
import pandas as pd
from roster_evidence import load_inputs, validate


class RosterEvidenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history, cls.evidence, cls.moves = load_inputs()

    def test_roster_and_deadline_ownership(self):
        assigned, later = validate(self.history,self.evidence,self.moves)
        self.assertEqual(len(assigned),518)
        self.assertEqual(len(set(assigned.values())),30)
        self.assertEqual(len(later),21)
        self.assertEqual(later.pid.nunique(),9)
        self.assertEqual(len(self.moves),46)
        self.assertTrue(all(assigned[t.pid]==t.src for t in self.moves.itertuples()))

    def test_transfers_and_knicks(self):
        assigned, _ = validate(self.history,self.evidence,self.moves)
        players = {r.name:assigned.get(r.pid) for r in self.history[['name','pid']].drop_duplicates().itertuples()}
        for name in ['DaQuan Jeffries','Dmytro Skapintsev','Jaylen Martin']:
            self.assertIsNone(players[name])
        for name,team in [('Kyle Lowry','CHA'),('Victor Oladipo','MEM'),('Theo Maledon','PHX'),
                          ('Taj Gibson','NY'),('Mitchell Robinson','NY'),('Dru Smith','MIA')]:
            self.assertEqual(players[name],team)

    def test_late_or_duplicate_evidence(self):
        rows=self.evidence.copy()
        rows.loc[0,'date']='2024-02-07'
        with self.assertRaisesRegex(ValueError,'Outside transaction'):
            validate(self.history, rows, self.moves)
        with self.assertRaisesRegex(ValueError,'one final disposition'):
            validate(self.history,pd.concat([self.evidence,self.evidence.iloc[:1]]),self.moves)

    def test_late_history_or_contradictory_play(self):
        history=self.history.copy()
        history.loc[history.index[0],'date']='2024-02-08'
        with self.assertRaisesRegex(ValueError,'precede'):
            validate(history,self.evidence,self.moves)
        history=self.history.copy()
        history.loc[(history.name=='Jaylen Martin')&(history.date=='2024-02-03'),'fga']=1
        with self.assertRaisesRegex(ValueError,'Positive statistics'):
            validate(history,self.evidence,self.moves)

    def test_mismatches_block_delivery(self):
        for field,value in [('last','2024-01-13'),('url',''),('dst','NY')]:
            rows=self.evidence.copy()
            rows.loc[0,field]=value
            with self.assertRaises(ValueError):
                validate(self.history,rows,self.moves)
        moves=self.moves.copy()
        moves.loc[moves.index[0],'src']='FAKE'
        with self.assertRaisesRegex(ValueError,'intervention conflicts'):
            validate(self.history,self.evidence,moves)


if __name__ == '__main__':
    unittest.main()
