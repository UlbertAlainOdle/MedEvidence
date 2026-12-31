"""Synthetic unit tests only; not clinical validation."""
import unittest
import json
from research.regional import evaluate, score2, hisayama, EU, AP

LABS={k:"mmol/L" for k in ("tc","hdl","ldl","tg","glu")}
BASE=dict(homeRegion="jp",age=50,sex="M",tc=5.5,hdl=1.3,ldl=3.2,tg=1.8,glu=5.8,
          sbp=140,dbp=85,waist=85,bpRx="no",smoke="yes",dm="no",tgRx="no",hdlRx="no",
          lipidFasting="yes",ldlMethod="direct",waistStandard="us",
          proteinuria="no",exercise="yes",regionalCvd="yes",regionalMets="yes",
          regionalLipids="yes")
def run(**changes):
    return evaluate(dict(BASE,**changes),LABS,True)

class RegionalTest(unittest.TestCase):
    def test_published_score2_examples(self):
        # SCORE2 2021 main paper example rounded to one decimal percent.
        self.assertAlmostEqual(score2(50,"M",True,140,5.5,1.3,0),.059,delta=.0006)
        self.assertAlmostEqual(score2(50,"M",True,140,5.5,1.3,3),.140,delta=.0006)
        self.assertAlmostEqual(score2(50,"F",True,140,5.5,1.3,0),.042,delta=.0006)
        self.assertAlmostEqual(score2(50,"F",True,140,5.5,1.3,3),.137,delta=.0006)

    def test_asia_published_examples(self):
        # Asia-Pacific original article examples rounded to whole percentage.
        self.assertAlmostEqual(score2(50,"M",False,140,5.5,1.3,0,True),.07,delta=.005)
        self.assertAlmostEqual(score2(50,"M",False,140,5.5,1.3,3,True),.14,delta=.005)
        self.assertAlmostEqual(score2(50,"F",False,140,5.5,1.3,0,True),.03,delta=.005)
        self.assertAlmostEqual(score2(50,"F",False,140,5.5,1.3,3,True),.13,delta=.005)

    def test_calibration(self):
        jp=run()[0]
        cn=run(homeRegion="cn_e")[0]
        fr=run(homeRegion="fr")[0]
        self.assertEqual(jp["values"]["calibration"],"低")
        self.assertEqual(cn["values"]["calibration"],"高")
        self.assertEqual(fr["values"]["calibration_version"],"Europe")
        self.assertGreater(cn["values"]["risk"],jp["values"]["risk"])
        self.assertEqual(AP["hk"],0)
        self.assertEqual(EU["de"],1)

    def test_no_silent_fallback(self):
        for c in ("multi","unspecified","mo","br","tw"):
            self.assertEqual(run(homeRegion=c)[0]["status"],"unsupported")
        self.assertEqual(run(dm="treated")[0]["status"],"ineligible")
        self.assertEqual(run(age=70)[0]["status"],"ineligible")
        self.assertEqual(run(regionalCvd="no")[0]["status"],"pending")
        self.assertEqual(evaluate(BASE,LABS,False)[0]["status"],"pending")

    def test_japan_waist_is_required_and_lipids_one_item(self):
        self.assertTrue(run()[1]["values"]["criterion_met"])
        self.assertFalse(run(waist=84.9)[1]["values"]["criterion_met"])
        self.assertFalse(run(sex="F",waist=89.9)[1]["values"]["criterion_met"])
        self.assertTrue(run(sex="F",waist=90)[1]["values"]["criterion_met"])
        # Low HDL and high TG = one combined group, cannot meet threshold alone.
        self.assertFalse(run(hdl=.8,sbp=120,dbp=70)[1]["values"]["criterion_met"])
        self.assertTrue(run(tg=1,hdl=1.3,tgRx="yes")[1]["values"]["criterion_met"])

    def test_china_mets_ogtt_missing(self):
        cn=run(homeRegion="cn",waist=90,glu=5.9,tg=1.0,hdl=1.3)[1]
        self.assertEqual(cn["status"],"partial")
        self.assertEqual(cn["missing"],["ogtt"])
        self.assertTrue(run(homeRegion="cn",waist=90,tg=1.0,hdl=1.3,ogtt=7.8)[1]["values"]["criterion_met"])
        self.assertFalse(run(homeRegion="cn",waist=90,tg=1.0,hdl=1.3,ogtt=7.79)[1]["values"]["criterion_met"])

    def test_harmonized_waist_must_be_explicit(self):
        r=run(homeRegion="us",waistStandard=None)[1]
        self.assertEqual(r["status"],"missing")
        self.assertIn("waistStandard",r["missing"])
        # Same country, chosen waist standard changes waist criterion only.
        u=run(homeRegion="us",waist=95)[1]
        e=run(homeRegion="us",waist=95,waistStandard="europid")[1]
        self.assertFalse(u["values"]["criteria"]["腰围"])
        self.assertTrue(e["values"]["criteria"]["腰围"])

    def test_japan_fasting_lipid(self):
        a=run(tg=1.8)[2]; b=run(tg=1.8,lipidFasting="no")[2]
        self.assertEqual(a["values"]["labels"]["TG"],"升高")
        self.assertEqual(b["values"]["labels"]["TG"],"未达升高切点")
        self.assertNotIn("TC",a["values"]["labels"])
        bad=run(lipidFasting="no",ldlMethod="calculated")[2]
        self.assertEqual(bad["status"],"partial")
        self.assertIn("LDL-C",bad["values"]["review"])
        self.assertEqual(run(homeRegion="cn",lipidFasting="no")[2]["status"],"ineligible")

    def test_lipid_units_and_inconsistent_values(self):
        units={**LABS,"tc":"mg/dL"}
        self.assertEqual(evaluate(BASE,units,True)[0]["status"],"invalid")
        self.assertEqual(run(ldl=5)[2]["status"],"invalid")
        self.assertEqual(run(hdl=6)[0]["status"],"invalid")
        self.assertEqual(run(age=True)[0]["status"],"invalid")

    def test_original_hisayama(self):
        r=run(regionalHisayama="yes")[3]
        self.assertEqual(r["values"]["points"]["年龄"],5)
        self.assertEqual(r["values"]["points"]["男性"],7)
        self.assertEqual(r["values"]["points"]["收缩压"],3)
        self.assertEqual(r["values"]["points"]["吸烟"],2)
        self.assertEqual(r["values"]["points"]["HDL-C"],1)
        self.assertEqual(r["values"]["points"]["LDL-C"],1)
        self.assertEqual(r["values"]["total_points"],19)
        self.assertAlmostEqual(r["values"]["risk"],1-.9696**__import__("math").exp(.144*19-2.4767))
        self.assertEqual(run(regionalHisayama="yes",proteinuria=None)[3]["status"],"missing")

    def test_json_and_us_profile(self):
        output=run(homeRegion="us")
        self.assertEqual(output[0]["status"],"ok")
        self.assertEqual(output[2]["status"],"ok")
        self.assertIn("LDL-C",output[2]["values"]["labels"])
        json.dumps(output,allow_nan=False)

if __name__ == "__main__":
    unittest.main()
