import sys,unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from research import domain
from research.evaluate_domain import assoc
import app

class DomainChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        x=np.random.default_rng(71).lognormal(size=(106,14))
        x[:,0]=np.arange(106)%2
        cls.frame=pd.DataFrame(x,columns=domain.KEYS)
        cls.ref=domain.Domain(cls.frame)

    def test_held_out_not_reference(self):
        for fold in (0,1,75,105):
            f,held=self.ref.folds[fold]
            self.assertEqual(f.z.shape,(105,14))
            x=self.frame.iloc[[fold]].values
            z=domain.transform(x,f.center,f.spread)
            self.assertGreater(np.linalg.norm(f.z-z,axis=1).min(),0)
            np.testing.assert_allclose(f.distances(x),held)

    def test_batch_and_label_invariance(self):
        x=self.frame.iloc[:3].copy()
        s=self.ref.score(x)
        x['Result']=[1,0,0]
        np.testing.assert_array_equal(s,self.ref.score(x[x.columns[::-1]]))
        for pos in range(3):
            np.testing.assert_array_equal(s[pos],self.ref.score(x.iloc[[pos]])[0])
        reordered=domain.Domain(self.frame.iloc[::-1])
        np.testing.assert_array_equal(s,reordered.score(x))

    def test_outlier(self):
        x=self.frame.iloc[[0]].copy()
        x.iloc[0,1:]=1e6
        np.testing.assert_array_equal(self.ref.score(x),[[100,100]])
        x.iloc[0,2]=np.nan
        with self.assertRaises(ValueError):self.ref.score(x)

    def test_association_ties(self):
        s=np.array([1,2,2,3,3,0])
        loss=np.array([.5,.2,.1,.7,.6,.8])
        e=loss>.4
        rho,auc=assoc(s[None,:],loss[None,:],e[None,:])
        self.assertAlmostEqual(rho[0],spearmanr(s,loss).statistic)
        self.assertAlmostEqual(auc[0],roc_auc_score(e,s))

    def test_reference_unavailable(self):
        with patch.object(domain,'reference',side_effect=FileNotFoundError):
            self.assertEqual(domain.describe({}),dict(available=False))
        with self.assertRaises(ValueError):domain.load_reference(BASE/'README.md')

    def test_guard_and_independence(self):
        d=dict(zip(domain.KEYS,['0',.48,1.6,265,115,24,11,25,6,3,40,2.3,68,290]),age=42,ifx='yes')
        payload=dict(data=d,modules=['I'],units={k:app.fields[k]['unit_or_codes'] for k in domain.KEYS[1:]},confirmed=True)
        with patch.object(domain,'reference',return_value=self.ref):
            baseline=app.evaluate(payload)
        self.assertTrue(baseline['domain']['available'])
        with patch.object(domain,'reference',side_effect=ValueError):
            self.assertEqual(app.evaluate(payload)['results'],baseline['results'])
        d['ifx']='no'
        self.assertNotIn('domain',app.evaluate(payload))
        d['ifx']='yes'
        d.pop('HB0')
        self.assertNotIn('domain',app.evaluate(payload))
