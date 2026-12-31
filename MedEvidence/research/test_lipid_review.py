"""Synthetic single and batch regression for contradictory lipid measurements."""
import unittest
from app import evaluate, fields


def assess(data, batch=False):
    units={k:fields[k]['unit_or_codes'] for k in data if k in fields}
    return evaluate(dict(data=data,units=units,modules=['R'],confirmed=True,
                         ranges={'tc':[None,1.9]},checked=['D02','P01']),batch_mode=batch)


class LipidReviewTests(unittest.TestCase):
    def test_consistency_and_dependencies(self):
        for hdl,ldl,expected in [(3,1,{'hdl','tc'}),(1,3,{'ldl','tc'}),
                                 (3,4,{'tc','hdl','ldl'}),(1,1,set()),(2,2,set())]:
            with self.subTest(hdl=hdl,ldl=ldl):
                data=dict(age=41,tc=2,hdl=hdl,ldl=ldl,tg=1.2,tp=72,ALB0=40)
                result=assess(data)
                self.assertEqual(set(result['review_fields']),expected)
                self.assertEqual(result,assess(data,True))
                self.assertEqual(result['notes'],[['tc','偏高']])
                ids={item['id'] for item in result['combined']}
                self.assertIn('P01',ids)
                self.assertEqual('D01' in ids,not expected)
                self.assertEqual('D02' in ids,not expected)
                self.assertEqual('D02' in result['pending'],bool(expected))
                self.assertEqual(len(result['problems']),len(expected-{'tc'}))


    def test_regional_review_not_missing(self):
        from research.test_regional import BASE, LABS
        for hdl,ldl in [(3,1),(1,3),(3,3)]:
            data=dict(BASE,tc=2,hdl=hdl,ldl=ldl)
            payload=dict(data=data,units=LABS,modules=['R'],confirmed=True)
            result=evaluate(payload)
            self.assertEqual(result,evaluate(payload,batch_mode=True))
            for entry in result['regional']:
                bad=set(entry['required']).intersection(result['review_fields'])
                if bad:
                    self.assertEqual(entry['status'],'invalid')
                    self.assertIn('复核',entry['summary'])
                    self.assertFalse(entry['missing'])
                    self.assertFalse(entry['values'])
                else:
                    self.assertEqual(entry['status'],'ok')
            del data['tg']
            lipids=next(e for e in evaluate(payload)['regional'] if e['id'].startswith('regional_lipid'))
            self.assertEqual(lipids['missing'],['tg'])
            self.assertIn('复核',lipids['summary'])

    def test_optional_tc_check_not_bypassed(self):
        from research.test_regional import BASE, LABS
        for hdl,available in [(1,True),(2,False),(3,False)]:
            data=dict(BASE,tc=2,hdl=hdl,ldl=3,regionalCvd='no',regionalMets='no',regionalLipids='no')
            result=evaluate(dict(data=data,units=LABS,modules=['R'],confirmed=True,checked=['G02','V01']))
            ids={i['id'] for i in result['combined']}
            self.assertEqual('G02' in ids,available)
            self.assertNotIn('V01',ids)
