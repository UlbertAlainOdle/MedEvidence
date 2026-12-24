"""Synthetic clinical scenarios only."""
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from decimal import Decimal as D
import app
from research.hepatitis import amap_band,display

def run(checks=('L04','L05'),hi=40,unit='g/L',**changes):
    d=dict(age=52,sex='M',PLT0=150,ALB0=40,tbil=10,ast=45)
    d.update(changes)
    d={k:v for k,v in d.items() if v is not None}
    units={k:app.fields[k]['unit_or_codes'] for k in d if k in app.labs}
    if 'ALB0' in d: units['ALB0']=unit
    out=app.evaluate(dict(data=d,checked=list(checks),confirmed=True,modules=['R'],
                          ranges={'ast':[None,hi]} if hi and 'ast' in d else {},units=units))
    return {x['id']:x for x in out['combined']}

class Hepatitis(unittest.TestCase):
    def test_baseline(self):
        r=run()
        # log10(10)=1, ALBI=-2.74, numerator=8.5948
        self.assertEqual(r['L04']['value'],'58.19')
        self.assertEqual(r['L05']['value'],'0.75')
        self.assertEqual(r,run(unit='g/dL',ALB0=4))
        self.assertNotIn('58.19',r['L04']['patient'])
        self.assertEqual(run(sex='F')['L04']['value'],'52.17')
    def test_amap(self):
        for x,b in [(-1,None),(0,'低'),(49.999,'低'),(50,'中'),(60,'中'),(60.001,'高'),(100,'高'),(101,None)]:
            self.assertEqual(amap_band(x),b)
        self.assertEqual(display(D('49.999'),[50,60]),'略低于50')
        self.assertNotIn('L04',run(PLT0=2000))
    def test_apri(self):
        for ast,b in [(30,'未超过筛查切点'),(30.001,'超过显著纤维化切点'),(60,'超过显著纤维化切点'),(60.001,'超过肝硬化切点')]:
            self.assertEqual(run(ast=ast)['L05']['band'],b)
        self.assertEqual(run(ast=60.001)['L05']['value'],'略高于1')
        self.assertNotIn('L05',run(hi=None))
        self.assertNotIn('L05',run(ast=0))
    def test_exclusions(self):
        for data in [dict(age=17),dict(age=None),dict(PLT0=None)]:
            self.assertFalse(run(**data))
        self.assertFalse(run(checks=[]))
        for data in [dict(sex=None),dict(tbil=0),dict(ALB0=None),dict(IBIL0=20),dict(tp=39)]:
            self.assertEqual(set(run(**data)),{'L05'})
        with self.assertRaises(ValueError):run(checks=['L03','L04'])
        with self.assertRaises(ValueError):run(unit='mg/L')
