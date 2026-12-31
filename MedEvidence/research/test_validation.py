import unittest
from research.validation import validate_cohort


class ValidationTests(unittest.TestCase):
    def test_rank_and_threshold(self):
        rows=[[.1,0],[.4,1],[.57,0],[.8,1]]
        out=validate_cohort(dict(pairs=rows),.57)
        self.assertEqual(out['metrics']['auc'],.75)
        self.assertAlmostEqual(out['metrics']['ap'],(1+2/3)/2)
        self.assertAlmostEqual(out['metrics']['brier'],(.01+.36+.57**2+.04)/4)
        self.assertEqual(out['confusion'],dict(tp=1,tn=1,fp=1,fn=1))
        self.assertEqual(sum(x['n'] for x in out['calibration']),4)
        self.assertEqual(out,validate_cohort(dict(pairs=rows),.57))

    def test_tied_scores(self):
        out=validate_cohort(dict(pairs=[[.5,0],[.5,1]]),.57)
        self.assertEqual(out['metrics']['auc'],.5)
        self.assertEqual(out['metrics']['ap'],.5)
        self.assertEqual(out['curves']['roc'],[(0,0),(1,1)])

    def test_invalid(self):
        for rows in [[],[[.2,0]],[[.1,True]],[[.6,2]],[[float('nan'),0]],[[1.5,1]],[[0,1]]*501]:
            with self.assertRaises(ValueError):
                validate_cohort(dict(pairs=rows),.57)
