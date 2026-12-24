import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from research.cardiorenal import framingham,kfre
from research.combined import analyze

def calculate(key,renal=None,**extra):
    data=dict(careRegion='cn',age=60,sex='M',sbp=125,dbp=75,bpRx='no',smoke='no',dm='no',
              waist=90,hdl=1.1,tg=1.7,glu=5.8,tc=5,Cr0=100,uacr=30)
    data.update(extra)
    data={k:v for k,v in data.items() if v is not None}
    primary={'K':(renal,'adult','G3b','')} if renal else {}
    return next((i for i in analyze(data,{},[key],primary) if i['id']==key),None)

class Profiles(unittest.TestCase):
    def test_published_example(self):
        self.assertAlmostEqual(framingham(61,False,180,47,124,False,True,False)[0],.1048,4)
        self.assertEqual(calculate('V01',sex='F',age=61,tc=180/38.67,hdl=47/38.67,sbp=124,smoke='yes')['value'],'10.5%')
        self.assertEqual(calculate('V01',age=53,tc=161/38.67,hdl=55/38.67,bpRx='yes',dm='treated')['value'],'15.6%')
    def test_primary_prevention(self):
        for changes in [dict(smoke=None),dict(age=29),dict(age=75),dict(tc=185),dict(hdl=5),dict(dm=None)]:
            self.assertIsNone(calculate('V01',**changes))
        for age in (30,74):self.assertTrue(calculate('V01',age=age))
    def test_kidney(self):
        self.assertIsNone(calculate('K04'))
        self.assertIsNone(calculate('K04',60))
        self.assertIsNone(calculate('K04',35,uacr=None))
        self.assertEqual(calculate('K04',35,uacr=460)['value'],'2 年 4.1% · 5 年 15.0%')
        for acr,group in [(29,'A1'),(30,'A2'),(300,'A2'),(301,'A3')]:
            self.assertTrue(calculate('K03',35,uacr=acr)['value'].endswith(group))
        self.assertLess(kfre(60,False,35,50,'非北美')[1],kfre(60,False,35,500,'非北美')[1])
    def test_population(self):
        self.assertIsNone(calculate('K04',35,careRegion=None,homeRegion='us'))
        with self.assertRaises(ValueError): calculate('K04',35,careRegion='unknown')
        for care in ('ca','us'):
            self.assertIn('0.9751 / 0.9240',calculate('K04',35,careRegion=care,homeRegion='cn')['formula'])
        self.assertEqual(calculate('K04',35,careRegion='js',homeRegion='us')['value'],calculate('K04',35)['value'])
        self.assertEqual(calculate('V01',homeRegion='us'),calculate('V01',homeRegion='cn'))
        self.assertEqual(calculate('K03',35,careRegion=None),calculate('K03',35,careRegion='ca'))
    def test_world_regions(self):
        from research.population import describe
        for area in ['mx','multi','unspecified','pr']:
            self.assertIsNone(calculate('K04',35,careRegion=area))
        for area in ['fr','jp','br','au','za','hk']:
            self.assertIn('0.9832 / 0.9365',calculate('K04',35,careRegion=area)['formula'])
        data=dict(results={'I':{}},combined=[{'id':'V01'}])
        info=describe(dict(careRegion='multi',homeRegion='unspecified'),data,[])
        self.assertEqual({v['level'] for v in info['items'].values()},{'PU'})
    def test_independent_context(self):
        from research.population import describe
        out=dict(results={'I':{},'K':(75,)},combined=[{'id':'V01'}])
        p=describe(dict(careRegion='js',homeRegion='us'),out,['K04'])['items']
        self.assertEqual([p[k]['level'] for k in ['I','V01','K04']],['P3','P1','na'])
        self.assertEqual(describe({},out,[])['items']['I']['level'],'PU')
        self.assertEqual(describe(dict(careRegion='ca'),out,[])['items']['I']['level'],'PU')
    def test_geography(self):
        from research.population import describe
        out=dict(results={'I':{}},combined=[{'id':'V01'}])
        for home,relation in [('cn_e','同区'),('cn_n','跨区'),('jp','跨国'),('fr','跨洲'),('ca','跨洲')]:
            p=describe(dict(careRegion='us',homeRegion=home),out,[])['items']
            self.assertIn(relation,p['I']['label'])
            self.assertEqual(p['I']['level'],{'同区':'P1','跨区':'P1','跨国':'P2','跨洲':'P3'}[relation])
            if home=='ca':self.assertEqual(p['V01']['level'],'P2')
        self.assertEqual(describe(dict(homeRegion='br'),out,[])['items']['V01']['level'],'P3')
        self.assertEqual(describe(dict(homeRegion='cn'),out,[])['items']['I']['level'],'P1')
    def test_metabolic(self):
        self.assertIn('待核实',calculate('G02')['band'])
        for x in [dict(ogtt=7.8),dict(glu=6.1),dict(sbp=130),dict(dbp=85),dict(dm='treated'),dict(bpRx='yes'),dict(hdl=1.03)]:
            self.assertEqual(calculate('G02',**x)['value'],'3 / 5')
        self.assertEqual(calculate('G02',sex='F',waist=85,hdl=1.04,ogtt=7.7)['band'],'未达到筛查标准')
        self.assertEqual(calculate('G02',sex='M',waist=85,ogtt=7.7)['value'],'1 / 5')
    def test_invalid(self):
        for x in [dict(dbp=125),dict(sbp=True),dict(uacr=0),dict(dm='unknown'),dict(waist=-3)]:
            with self.assertRaises(ValueError):calculate('G02',**x)
        for pair in [['K04','D02'],['K04','D03'],['G02','E02']]:
            with self.assertRaises(ValueError): analyze({}, {},pair,{})
