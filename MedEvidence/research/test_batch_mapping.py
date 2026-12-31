import io,unittest
from openpyxl import Workbook
from research.batch import inspect,parse
FIELDS={'HB0':{'unit_or_codes':'g/L','label':'血红蛋白'},'neu':{'unit_or_codes':'10^9/L','abbr':'NEUT#','label':'中性粒细胞绝对计数'},'neup':{'unit_or_codes':'%','abbr':'NEUT%','label':'中性粒细胞比例'}}
ARGS=(FIELDS,list(FIELDS),{'HB0':('g/dL','10')})
def scan(raw,kind='csv',**kw):return inspect(raw,kind,*ARGS,**kw)
def run(raw,kind='csv',**kw):return parse(raw,kind,*ARGS,{'W01'},{'cn','jp'},**kw)
class MappingTest(unittest.TestCase):
    def test_age(self):
        raw='Age, HGB (g/L), Sex\n42,115,Female\n'.encode()
        result=scan(raw)
        self.assertEqual([c['target'] for c in result['columns']],['age','HB0','sex'])
        self.assertEqual(result['columns'][1]['unit'],'g/L')
        self.assertEqual(run(raw)[0]['payload']['data'],{'age':42,'HB0':115.0,'sex':'F'})
    def test_gb18030_semicolon(self):
        raw='年龄;血红蛋白（g/L）;性别\n40;120;女\n'.encode('gb18030')
        self.assertEqual(run(raw)[0]['payload']['data'],{'age':40,'HB0':120.0,'sex':'F'})
    def test_tsv(self):
        raw=' AGE (years)\tHb[g/dL]\n42\t12.2\n'.encode('utf-16')
        self.assertEqual(run(raw,'tsv')[0]['payload']['units'],{'HB0':'g/dL'})
    def test_manual_units_skip(self):
        raw=b'Age,Hb,Mystery,Notes\n42,11.5,1.3,synthetic\n'
        c=scan(raw)['columns']
        self.assertEqual(c[0]['target'],'age');self.assertEqual(c[1]['target'],'HB0')
        self.assertIsNone(c[1]['unit']);self.assertIsNone(c[2]['target'])
        rows=run(raw,mapping=[['age',None],['HB0','g/dL'],['neu','10^9/L'],None])
        self.assertEqual(rows[0]['payload']['data'],{'age':42,'HB0':11.5,'neu':1.3})
        self.assertNotIn('synthetic',str(rows))
    def test_duplicate_and_count_fraction(self):
        raw=b'Age,AGE,NEUT#[10^9/L],NEUT%[%]\n41,42,1.2,50\n'
        c=scan(raw)['columns']
        self.assertEqual([x['target'] for x in c],[None,None,'neu','neup'])
        with self.assertRaises(ValueError):run(raw,mapping=[['age',None],['age',None],['neu','10^9/L'],['neup','%']])
        self.assertEqual(run(raw,mapping=[None,['age',None],['neu','10^9/L'],['neup','%']])[0]['payload']['data']['age'],42)
    def test_drop_numeric_only(self):
        raw=b'Age,Hb[g/L],NEUT#[10^9/L]\n42,120,bad\n43,NA,2.1\n'
        self.assertIn('error',run(raw)[0])
        r=run(raw,drop_invalid=True)
        self.assertEqual(r[0]['payload']['data'],{'age':42,'HB0':120.0})
        self.assertTrue(r[0]['issues']);self.assertEqual(r[1]['payload']['data'],{'age':43,'neu':2.1})
        raw=b'Gender,Hb[g/L]\n0,120\n';self.assertEqual(scan(raw)['columns'][0]['target'],'sex')
        self.assertIn('error',run(raw,mapping=[['sex',None],['HB0','g/L']],drop_invalid=True)[0])
    def test_sheet_header_blank(self):
        book=Workbook();book.active.title='Cover';book.active.append(['Title'])
        sheet=book.create_sheet('Patients');sheet.append(['Synthetic']);sheet.append(['Age',None,'Hb (g/L)']);sheet.append([46,'note',123])
        raw=io.BytesIO();book.save(raw)
        result=scan(raw.getvalue(),'xlsx',sheet_index=1,header_row=2)
        self.assertEqual(result['sheets'],['Cover','Patients']);self.assertEqual(result['columns'][1]['header'],'')
        row=run(raw.getvalue(),'xlsx',sheet_index=1,header_row=2,mapping=[['age',None],None,['HB0','g/L']])[0]
        self.assertEqual(row['row'],3);self.assertEqual(row['payload']['data']['age'],46)
    def test_ref_unit_mismatch(self):
        raw=b'Hb[g/L],lo:Hb[g/dL]\n125,12\n'
        with self.assertRaises(ValueError):run(raw)
    def test_do_not_guess(self):
        raw='Age (months),Hb,NEUT#[×10⁹/L],NEUT%[%]\n42,120,1.3,40\n'.encode()
        items=scan(raw)['columns']
        self.assertIsNone(items[0]['target']);self.assertIsNone(items[1]['unit'])
        self.assertEqual(items[2]['unit'],'10^9/L')
        self.assertEqual(items[3]['unit'],'%')
if __name__=='__main__':unittest.main()
