import unittest
from reference import egfr, fib4, hb_grade, gfr_category


class ReferenceChecks(unittest.TestCase):
    def test_gfr_category(self):
        for threshold, above, below in [(90,'G1','G2'),(60,'G2','G3a'),(45,'G3a','G3b'),
                                         (30,'G3b','G4'),(15,'G4','G5')]:
            self.assertEqual(gfr_category(threshold)[0], above)
            self.assertEqual(gfr_category(threshold-0.001)[0], below)
        for bad in [0,-1,float("nan"),None]:
            with self.assertRaises(ValueError):
                gfr_category(bad)

    def test_k01(self):
        for sex, cr, expected in [('F',61.88,105.297601149),('M',79.56,104.049012993)]:
            self.assertAlmostEqual(egfr(50,sex,cr,renal_ok=True)[0], expected, 7)
        self.assertEqual(egfr(18,'M',100,renal_ok=True)[1], 'review_young_adult')
        self.assertLess(egfr(50,'M',110,renal_ok=True)[0],104)
        self.assertGreater(egfr(50,'F',55,renal_ok=True)[0],106)
        for args in [(17,'F',80,True),(55,'?',80,True),(50,'F',0,True),(50,'F',80,None)]:
            with self.assertRaises(ValueError):
                egfr(*args[:3],renal_ok=args[3])

    def test_l01(self):
        for ast, expected in [(25.999,'low'),(26,'secondary'),(53.4,'secondary'),(53.401,'review_high')]:
            v, flag = fib4(50,ast,25,200,fatty_liver_path=True,acute=False)
            self.assertAlmostEqual(v,ast/20)
            self.assertEqual(flag,expected)
        for age, alt, acute in [(34,25,False),(66,25,False),(55,0,False),(55,25,True),(55,25,None)]:
            with self.assertRaises(ValueError):
                fib4(age,26,alt,200,fatty_liver_path=True,acute=acute)

    def test_h01(self):
        kw = dict(pregnant=False,smoking=False,altitude_m=0,adjusted=False)
        for sex,hb,flag in [('F',79.9,'severe'),('F',80,'moderate'),('F',110,'mild'),
                            ('F',120,'not_below_cutoff'),('M',129.9,'mild'),('M',130,'not_below_cutoff')]:
            self.assertEqual(hb_grade(45,sex,hb,**kw),flag)
        for change in [dict(altitude_m=500),dict(smoking=None),dict(adjusted=True),dict(pregnant=True)]:
            with self.assertRaises(ValueError):
                hb_grade(45,'F',120,**(kw | change))
        for hb in (None, '<80', float('nan'), True, -1):
            with self.assertRaises(ValueError):
                hb_grade(45,'F',hb,**kw)


if __name__ == '__main__':
    unittest.main()
