"""Offline build only. Never called by the workstation."""
from pathlib import Path
import os,sys,json
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold,cross_val_predict
from xgboost import XGBClassifier

base=Path(__file__).resolve().parents[1]
os.chdir(base.parent)
sys.path.insert(0,str(base.parent/'paper_run'))
import risk_stratification as r
import predict as p

def matrix(x):
    return pd.DataFrame(p.pipeline.transform(x),columns=p.columns)[p.features]

x,y=r.load_data('train_split.csv')
pipe=r.Pipeline([('imp',r.SimpleImputer(strategy='median').set_output(transform="pandas")),
                 ('win',r.Winsorizer()),('eng',r.UltimateFeatureEngineer()),('var',r.VarianceThreshold(1e-4))])
pipe.fit(x,y)
def original(data):
    cols=np.array(pipe['eng'].get_feature_names_out())[pipe['var'].get_support()]
    return pd.DataFrame(pipe.transform(data),columns=cols)[p.features]
z=original(x)
np.testing.assert_allclose(z,matrix(x),atol=1e-12)
cv=StratifiedKFold(10,shuffle=True,random_state=42)
oof=cross_val_predict(XGBClassifier(**r.BEST_PARAMS,tree_method='hist',random_state=42,n_jobs=1),z,y,cv=cv,method='predict_proba')
threshold=float(np.median(oof[:,1]))
clf=XGBClassifier(**r.BEST_PARAMS,**r._gpu_params(),random_state=42)
clf.fit(z,y)
clf.set_params(device='cpu')
for f in ['test_split.csv','External Verification00.csv']:
    data,target=r.load_data(f)
    np.testing.assert_allclose(original(data),matrix(data),atol=1e-12)
    q=clf.predict_proba(original(data))[:,1]
    print(f,threshold,(q>=threshold).sum(),target.values[q>=threshold].sum(), 'main diff',abs(q-p.predict(data).probability.values).max())
    if f.startswith('External'):
        assert (q>=threshold).sum()==38 and target.values[q>=threshold].sum()==35
clf.save_model(base/'models/strata.ubj')
(base/'models/strata.json').write_text(json.dumps({'threshold':threshold}),encoding='utf8')
