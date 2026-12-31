import unittest
from research import batch
from app import app,fields,labs,ALTERNATE,catalog,population
def inspect(raw):return batch.inspect(raw,'csv',fields,labs,ALTERNATE)
def parse(raw,mapping=None):return batch.parse(raw,'csv',fields,labs,ALTERNATE,{r['id'] for r in catalog()},set(population.REGIONS),mapping)
class GeneralBatchTest(unittest.TestCase):
    def test_sex_encoding_is_explicit(self):
        raw=b'Age,Gender,HB0[g/L]\n42,0,120\n43,1,130'
        self.assertEqual(inspect(raw)['columns'][1]['target'],'sex')
        mapping=[['age',None],['sex',None],['HB0','g/L']]
        self.assertTrue(all('error' in row for row in parse(raw,mapping)))
        mapping[1]=['sex',None,'0F1M']
        self.assertEqual([r['payload']['data']['sex'] for r in parse(raw,mapping)],['F','M'])
        mapping[1]=['sex',None,'0M1F']
        self.assertEqual([r['payload']['data']['sex'] for r in parse(raw,mapping)],['M','F'])
        mapping[1]=['sex',None,'bad']
        with self.assertRaises(ValueError):parse(raw,mapping)
    def test_outcome_protected(self):
        raw=b'Age,Result,HB0[g/L]\n42,1,120'
        c=inspect(raw)['columns'][1]
        self.assertTrue(c['protected']);self.assertEqual(c['samples'],[])
        with self.assertRaises(ValueError):parse(raw,[['age',None],['Cr0','µmol/L'],['HB0','g/L']])
        self.assertNotIn('Result',parse(raw,[['age',None],None,['HB0','g/L']])[0]['payload']['data'])
    def test_row_scope_declared(self):
        raw=b'HB0[g/L],modules,checked,excluded\n120,H,W01,E01\n130,,,'
        a,b=parse(raw)
        self.assertEqual(a['declared'],{'modules':True,'checked':True,'excluded':True})
        self.assertEqual(a['payload']['modules'],['H'])
        self.assertEqual(a['payload']['excluded'],['E01'])
        self.assertFalse(any(b['declared'].values()))
    def test_no_legacy_replay_endpoint(self):
        c=app.test_client()
        self.assertEqual(c.post('/ifx-replay',base_url='http://127.0.0.1',headers={'Origin':'http://127.0.0.1'},json={}).status_code,404)
if __name__=='__main__':unittest.main()
