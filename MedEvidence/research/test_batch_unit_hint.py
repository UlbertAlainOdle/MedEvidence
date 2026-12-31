import unittest
from research.batch import inspect,parse

FIELDS={k:{'unit_or_codes':u} for k,u in [('HB0','g/L'),('ALB0','g/L'),('Cr0','µmol/L'),('CRP0','mg/L'),('glu','mmol/L')]}
ALT={'HB0':('g/dL','10'),'ALB0':('g/dL','10'),'Cr0':('mg/dL','88.4'),'CRP0':('mg/dL','10')}
def scan(raw):return inspect(raw.encode(), 'csv',FIELDS,list(FIELDS),ALT)['columns']

class UnitHintTest(unittest.TestCase):
    def test_both_scales(self):
        for name,metric,other,values_a,values_b in [
            ('HB0','g/L','g/dL','112,125,141','11.2,12.5,14.1'),
            ('ALB0','g/L','g/dL','32,41,45','3.2,4.1,4.5'),
            ('Cr0','µmol/L','mg/dL','64,88,102','0.72,1.0,1.15')]:
            for unit,values in [(metric,values_a),(other,values_b)]:
                col=scan(name+'\n'+values.replace(',','\n'))[0]
                self.assertIsNone(col['unit'])
                self.assertEqual(col['unitHint']['candidate'],unit)
                self.assertEqual(col['unitHint']['status'],'candidate')
                self.assertEqual(col['unitHint']['count'],3)
    def test_all_rows_not_first_five(self):
        h=scan('HB0\n110\n125\n120\n130\n122\n12')[0]['unitHint']
        self.assertIsNone(h['candidate']);self.assertEqual(h['count'],6)
        self.assertEqual(h['min'],12);self.assertEqual(h['max'],130)
    def test_uncertainty(self):
        for raw in ('HB0\n120\n130','HB0\n120\n130\n0','HB0\n120\n130\n140\nBAD','HB0\n120\n130\n140\n250','HB0\n120\n130\n140\n=1+2'):
            self.assertIsNone(scan(raw)[0]['unitHint']['candidate'])
    def test_missing_keeps_count(self):
        h=scan('HB0,age\n120,40\nNA,41\n130,42\n140,43\n,44')[0]['unitHint']
        self.assertEqual(h['candidate'],'g/L');self.assertEqual(h['missing'],2);self.assertEqual(h['median'],130)
    def test_ambiguous_crp_and_only_one_supported(self):
        cols=scan('CRP0,glu\n2,90\n4,95\n10,100')
        for c in cols:
            self.assertIsNone(c['unitHint']['candidate']);self.assertIsNone(c['unit'])
    def test_declared_and_conflict(self):
        a,b,c=scan('HB0[g/L],ALB0[g/dL],Cr0[unknown]\n12,4,80\n13,4.1,90\n14,4.2,100')
        self.assertIsNone(a['unit']);self.assertTrue(a['declaredUnit']);self.assertEqual(a['unitHint']['status'],'conflict')
        self.assertEqual(b['unit'],'g/dL');self.assertEqual(b['unitHint']['status'],'declared')
        self.assertIsNone(c['unit']);self.assertEqual(c['unitHint']['status'],'unsupported')
    def test_duplicate_no_hint_and_no_identity_values(self):
        a,b,c=scan('HB0,HGB,Patient ID\n12,120,SYN001\n13,130,SYN002\n14,140,SYN003')
        self.assertIsNone(a['unitHint']);self.assertIsNone(b['unitHint']);self.assertIsNone(c['unitHint']);self.assertEqual(c['samples'],[])
    def test_confirmed_mapping_preserves_raw_value(self):
        raw=b'HB0\n12.1\n13.2\n14.3'
        opts=(raw,'csv',FIELDS,list(FIELDS),ALT,set(),{'cn'})
        with self.assertRaises(ValueError):parse(*opts)
        rows=parse(*opts,mapping=[['HB0','g/dL']])
        self.assertEqual(rows[0]['payload']['data']['HB0'],12.1)
        self.assertEqual(rows[0]['payload']['units']['HB0'],'g/dL')

if __name__=='__main__':unittest.main()
