"""Synthetic parser tests only."""
import unittest,io
from research.batch import parse
from openpyxl import Workbook
FIELDS={'HB0':{'unit_or_codes':'g/L'},'neu':{'unit_or_codes':'10^9/L'}}
def run(raw,k='csv'):
    return parse(raw,k,FIELDS,list(FIELDS),{'HB0':('g/dL','10')},{'W01'},{'cn','jp'})
class BatchTest(unittest.TestCase):
    def test_csv(self):
        rows=run(b'age,HB0[g/L],lo:HB0,modules,homeRegion\n40,115,120,R,cn\n42,=1+2,,R,jp\n40,130,140,I,cn\n')
        self.assertEqual(len(rows),3)
        self.assertEqual(rows[0]['payload']['ranges'],{'HB0':[120.0,None]})
        self.assertFalse(rows[0]['payload']['confirmed'])
        self.assertIn('error',rows[1])
        self.assertEqual(rows[2]['payload']['modules'],['I'])
    def test_units(self):
        with self.assertRaises(ValueError):run(b'HB0\n115\n')
        self.assertEqual(run(b'HB0[g/dL]\n11.5\n')[0]['payload']['units'],{'HB0':'g/dL'})
    def test_xlsx(self):
        book=Workbook();sheet=book.active;sheet.append(['HB0[g/L]','age']);sheet.append([125,40]);sheet.append(['=2+3',40])
        raw=io.BytesIO();book.save(raw)
        rows=run(raw.getvalue(),'xlsx')
        self.assertEqual(rows[0]['payload']['data']['HB0'],125)
        self.assertIn('error',rows[1])
    def test_invalid(self):
        self.assertIn('error',run(b'HB0[g/L],lo:HB0,hi:HB0\n125,140,120\n')[0])
        with self.assertRaises(ValueError):run(b'HB0[g/L],name\n125,test\n')
if __name__=='__main__':unittest.main()
