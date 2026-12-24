import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
from research.extended import audit
from research.stability import variations,sample
import numpy as np

def run(data,checks=(),ranges=None):
    data={'age':40,**data}
    units={k:app.fields[k]['unit_or_codes'] for k in data if k in app.labs}
    return app.evaluate(dict(data=data,modules=['H'] if 'hb' in data else ['R'],units=units,
                          ranges=ranges or {},confirmed=True,checked=list(checks)))

def codes(*args):
    return {r['id']:r['doctor'] for r in run(*args)['combined']}

class Extended(unittest.TestCase):
    def test_anc(self):
        for x,g in [(0,'重度'),(.49,'重度'),(.5,'中度'),(1,'轻度')]:
            self.assertIn(g,codes(dict(neu=x),['W01'],{'neu':[1.5,None]})['W01'])
        for x,lo in [(1.5,1.5),(1,1.9),(1,None)]:
            self.assertFalse(codes(dict(neu=x),['W01'],{'neu':[lo,7]}))
    def test_eos(self):
        for x,g in [(.51,'轻度'),(1.5,'中度'),(5,'中度'),(5.1,'重度')]:
            self.assertIn(g,codes(dict(eos=x),['W02'])['W02'])
        self.assertFalse(codes(dict(eos=.5),['W02']))
        self.assertFalse(codes(dict(eos=2,age=17),['W02']))
        self.assertFalse(codes(dict(eos=2,wbc=1),['W02']))
    def test_rbc(self):
        d=dict(HB0=100,sex='F',hb='yes',altitude=10,mcv=90,rdw=18,ret=4,ldh=350,IBIL0=35)
        r={k:[None,v] for k,v in dict(rdw=15,ret=3,ldh=300,IBIL0=20).items()}
        self.assertEqual(set(codes(d,['H04'],r)),{'H02','H03','H04'})
        self.assertNotIn('H04',codes(d,[],r))
        self.assertNotIn('H04',codes(dict(d,tbil=10),['H04'],r))
        self.assertNotIn('H03',codes(dict(d,HB0=130),[],r))
        self.assertIn('H',run(dict(d,rbc=4,mch=50))['blocked'])
    def test_albi(self):
        for alb,g in [(40,1),(30,2),(20,3)]:
            self.assertIn('Grade '+str(g),codes(dict(ALB0=alb,tbil=10),['L03'])['L03'])
        for extra in [dict(tp=25),dict(DBIL0=11),dict(tbil=0)]:
            self.assertFalse(codes({**dict(ALB0=40,tbil=10),**extra},['L03']))
        self.assertFalse(codes(dict(ALB0=40,tbil=10)))
    def test_gates(self):
        self.assertIn('达到',codes(dict(na=140,glu=31.8,urea=8.2),['E02'])['E02'])
        for k in ['pot','mg','phos']:
            self.assertIn('N01',codes({k:.6},['N01'],{k:[.7,None]}))
            self.assertFalse(codes({k:.7},['N01'],{k:[.7,None]}))
            self.assertFalse(codes({k:.6},['N01']))
        for d in [dict(apob=1.3),dict(hscrp=2)]:
            self.assertIn('D03',codes(d,['D03']))
        self.assertFalse(codes(dict(apob=1.29,hscrp=1.99),['D03']))
        for pair in [('G01','E02'),('D02','D03')]:
            with self.assertRaises(ValueError): run(dict(glu=3),pair)
    def test_audit(self):
        self.assertFalse(audit(dict(wbc=5,neup=50,neu=2.51,rbc=4,hct=36,mcv=90,HB0=120,mch=30,mchc=333)))
        self.assertTrue(run(dict(wbc=5,neu=.8,neup=60))['problems'])
        self.assertFalse(codes(dict(wbc=5,neu=.8,neup=60),['W01'],{'neu':[1.5,None]}))
        self.assertEqual(len(audit(dict(rbc=4,hct=36,mcv=60,HB0=120,mch=3,mchc=33))),3)
    def test_stability(self):
        y=np.array([1,1,0,0,0])
        idx=sample(y,np.random.default_rng(91))
        self.assertEqual(y[idx].sum(),2)
        np.testing.assert_array_equal(np.sort(idx),idx)
        sd,w,f=variations(np.array([[.57,.57],[.56,.8]]),np.array([.57,.56]))
        np.testing.assert_allclose(f,[.5,1])
        np.testing.assert_allclose(w,[.009,.207])
        self.assertAlmostEqual(sd[0],.01/np.sqrt(2))
