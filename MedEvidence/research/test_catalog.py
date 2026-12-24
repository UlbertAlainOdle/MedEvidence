"""No patient data. Test catalogue and quality checks."""
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app


def sample(data, intervals=None, modules=None):
    units={k:app.fields[k]['unit_or_codes'] for k in data if k in app.labs}
    return app.evaluate(dict(data=data,modules=modules or ['R'],units=units,
                             ranges=intervals or {},confirmed=True))


class CatalogTests(unittest.TestCase):
    def test_every_item(self):
        self.assertEqual(len(set(app.labs)),71)
        for k in app.labs:
            with self.subTest(k=k):
                self.assertEqual(sample({k:5},{k:[1,4]})['notes'],[[k,'偏高']])
                self.assertEqual(sample({k:5},{k:[5,None]})['notes'],[])
                self.assertEqual(sample({k:5},{k:[None,5]})['notes'],[])
                self.assertEqual(sample({k:5},{k:[6,8]})['notes'],[[k,'偏低']])
                self.assertEqual(sample({k:5})['notes'],[])
    def test_invalid(self):
        for data,intervals in [({'monp':101},{}),({'neu':-1},{}),({'tg':2},{'tg':[5,4]}),({},{}),({'glu':'<3'}, {})]:
            with self.assertRaises(ValueError):
                sample(data,intervals)
    def test_conflict(self):
        for d in [dict(wbc=3,neu=4),dict(tbil=5,DBIL0=6),dict(tp=30,ALB0=35),dict(tc=3,hdl=5)]:
            self.assertTrue(sample(d)['problems'])
        self.assertIn('I',sample(dict(wbc=2,Lyn0=3),modules=['I'])['blocked'])
    def test_iron_rounding_and_decision_boundary(self):
        for fe,tsat,blocked in [(6,12,False),(6,14,False),(6,14.1,True),
                                (7.99,16,True),(8,15.9,True),(8,16,False),(18,12,True)]:
            with self.subTest(fe=fe,tsat=tsat):
                out=sample(dict(fe=fe,tibc=50,tsat=tsat))
                self.assertEqual(bool(out['problems']),blocked)
                self.assertEqual('tsat' in out['review_fields'],blocked)
                self.assertEqual(bool(out['combined']),not blocked)
        self.assertFalse(sample(dict(tsat=12))['problems'])
        self.assertTrue(sample(dict(fe=6,tibc=0))['problems'])
    def test_component_tolerance(self):
        for d in [dict(tp=70,ALB0=38,glob=32.5),dict(tbil=20,DBIL0=6,IBIL0=13.5)]:
            self.assertFalse(sample(d)['problems'])
        for d in [dict(tp=70,ALB0=38,glob=15),dict(tbil=20,DBIL0=6,IBIL0=9)]:
            self.assertEqual(set(sample(d)['review_fields']),set(d))
    def test_bounds(self):
        data={k:(lo+hi)/2 for k,(lo,hi) in app.limits.items()}
        data['Cr0']=app.limits['Cr0'][1]+1
        self.assertTrue(next(x for x in app.coverage(data) if x['id']=='Cr0')['outside'])
