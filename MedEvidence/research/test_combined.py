import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from research.combined import analyze,RULES


def run(d,checks=(),primary=None,ranges=None):
    return {r['id']:r['doctor'] for r in analyze(d,ranges or {},list(checks),primary or {})}


class Evidence(unittest.TestCase):
    def test_kidney(self):
        for sex,cr,factor in [('F',61.88,.963),('M',79.56,1)]:
            d=dict(age=50,sex=sex,Cr0=cr,cys=.8)
            self.assertFalse(run(d,['K02']))
            self.assertIn(f'{135*.9961**50*factor:.1f}',run(d,['K02'],{'K':True})['K02'])
    def test_iron(self):
        d=dict(age=40,HB0=103,mcv=79,ferr=75,fe=8,tibc=60)
        h={'H':'moderate'}
        a=run(d,['I03'],h)
        self.assertNotIn('I03',a)
        self.assertIn('小细胞',a['H02'])
        self.assertIn('13.3%',a['T01'])
        self.assertIn('并存',run(dict(d,tsat=15),['I03'],h)['I03'])
        self.assertNotIn('I03',run(dict(d,tsat=16),['I03'],h))
        self.assertNotIn('I03',run(dict(d,tsat=10,ferr=101),['I03'],h))
        self.assertIn('慢性病',run(dict(d,fe=6,tsat=10,ferr=101),['I03'],h)['I03'])
    def test_lipids(self):
        d=dict(age=50,tc=6.2,ldl=4.1,tg=2.3,hdl=1.3)
        self.assertNotIn('D02',run(d))
        self.assertIn('non-HDL-C 升高',run(d,['D02'])['D02'])
        self.assertFalse(run(dict(d,hdl=7),['D02']))
    def test_glucose(self):
        d=dict(age=42,glu=7,a1c=5.7)
        self.assertFalse(run(d))
        self.assertIn('不一致',run(d,['G01'])['G01'])
        self.assertFalse(run(d,['G01'],{'H':'mild'}))
    def test_liver(self):
        for alt,pattern in [(80,'胆汁淤积型'),(120,'混合型'),(200,'肝细胞型')]:
            d=dict(alt=alt,alp=100)
            self.assertFalse(run(d,['L02']))
            self.assertIn(pattern,run(d,['L02'],ranges={'alt':[0,40],'alp':[None,100]})['L02'])
    def test_coag(self):
        self.assertIn('APTT 超过',run(dict(aptt=40,pt_sec=12),ranges={'aptt':[None,39],'pt_sec':[10,12]})['C01'])
    def test_electrolytes(self):
        vals=dict(na=140,cl=104,co2=24)
        self.assertFalse(run(vals))
        self.assertIn('12 mmol/L',run(vals,['E01'])['E01'])
    def test_proteins(self):
        vals=dict(tp=70,ALB0=40)
        keys=['P01','P02']
        self.assertIn('30 g/L',run(vals,keys)['P01'])
        self.assertNotIn('P02',run(vals,keys))
        self.assertIn('1.33',run(dict(vals,glob=30),keys)['P02'])
        self.assertFalse(run(dict(vals,tp=25,glob=30),keys))
    def test_b12(self):
        for value,tag in [(179,'低于'),(180,'不确定'),(350,'不确定'),(351,'可能性较低')]:
            self.assertIn(tag,run(dict(age=40,b12=value),['B01'])['B01'])
