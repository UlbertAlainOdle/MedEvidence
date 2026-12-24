"""Public candidate screening. No patient-level data saved or transmitted."""
from pathlib import Path
from io import BytesIO
import requests,pandas as pd
from concurrent.futures import ThreadPoolExecutor
import hashlib
BASE=Path(__file__).resolve().parents[1]
def table(n):
    url=f'https://pmc-oa-opendata.s3.amazonaws.com/PMC9088028.1/12876_2022_2304_MOESM{n}_ESM.xlsx'
    r=requests.get(url,timeout=50)
    r.raise_for_status()
    x=pd.read_excel(BytesIO(r.content),engine='openpyxl',dtype=object)
    expected=['2650757c26adc5d2a2c271c4d244cc55fb34f48a242583463f4d615e87aee52e',
              '09620706d1d4d407d0e052f6faa0b65c6a1bf1efcc8be52596952f755075ab35',
              '5027ff1f2e8b6c1c6a820b79ff7bfd4cd261cdcbbaffffb5e8ad0d6963104aa9']
    assert hashlib.sha256(r.content).hexdigest()==expected[n-1]
    return x
with ThreadPoolExecutor(3) as pool:
    baseline,follow,clinical=pool.map(table,[1,2,3])
features=['M0','Lyn0','PLT0','HB0','ESR0','CRP0','ALB0']
clean=lambda s: ''.join(s.lower().split())
assert [clean(baseline.columns[j]) for j in [7,6,3,2,12,11,10]]==['mo1','ly1','plt1','hb1','esr1','crp1','alb1']
x=baseline.iloc[:,[0,7,6,3,2,12,11,10]].copy()
x.columns=['key']+features
assert 'IFX' in follow.columns[3] and 'MH' in follow.columns[-1]
y=follow.iloc[:,[0,3,-1]].copy()
y.columns=['key','IFX','MH']
z=clinical.iloc[:,[0,3,-1]].copy()
z.columns=['key','IFX_check','check']
for frame in (x,y,z):
    assert frame.key.notna().all() and frame.key.is_unique
d=x.merge(y,on='key',validate='1:1').merge(z,on='key',validate='1:1')
print('joined',len(d),'label mismatches',(d.MH!=d.check).sum())
print('IFX mismatches',(d.IFX!=d.IFX_check).sum())
assert len(d)==348 and d.IFX.equals(d.IFX_check) and d.MH.equals(d.check)
d=d.apply(pd.to_numeric,errors='coerce')
d=d[d.IFX.eq(1)]
print('IFX',len(d),'labeled',d.MH.isin([0,1]).sum(),'complete',d[features].notna().all(axis=1).sum())
def keys(frame):
    return list(frame[features].dropna().round(6).itertuples(index=False,name=None))
for part in ('train_split','test_split','External Verification00'):
    ref=set(keys(pd.read_csv(BASE.parent/(part+'.csv'))))
    print(part,'exact seven-field matches',sum(row in ref for row in keys(d)))
# Predefined sensitivity analysis only. No endpoint-dependent exclusion or fitting.
import numpy as np,sys
from sklearn.metrics import roc_auc_score,confusion_matrix,brier_score_loss
model_dir=BASE.parent/'paper_run'
for name,expected in [('reproduced_best_model.joblib','28a9f22fd07af66e84955ebd09a86a56281cc76c767658bf3f7bf630e81a32ef'),
                      ('inference_pipeline.joblib','1fa715fd3a9ce64e3de4b9b8e4bce593d77519d12d325a6112d638f50ff02532')]:
    assert hashlib.sha256((model_dir/name).read_bytes()).hexdigest()==expected
sys.path.insert(0,str(model_dir))
import predict as frozen
assert frozen.THRESHOLD==.57
assert list(frozen.pipeline['imputer'].feature_names_in_)==frozen.RAW_FEATURES
assert frozen.pipeline['imputer'].strategy=='median'
x=d[features].dropna().astype(float)
print('median',x.median().round(3).to_dict(),'nonpositive',x.le(0).sum().to_dict())
ref=pd.concat([pd.read_csv(BASE.parent/(part+'.csv'))[features] for part in ('train_split','test_split','External Verification00')])
match=(x.to_numpy().round(6)[:,None,:]==ref.to_numpy().round(6)[None,:,:]).sum(2).max(1)
print('matches',np.bincount(match,minlength=8))
raw=x.reindex(columns=frozen.RAW_FEATURES)
pred=frozen.predict(raw)
assert len(pred)==len(x)
print('missing entire columns',raw.columns[raw.isna().all()].tolist())
# Compare against published MH only after generating scores.
y=d.loc[x.index,'MH'].astype(int).to_numpy()
assert set(y)=={0,1}
for cutoff in [5,6,7]:
    keep=match<cutoff
    p=pred.probability.to_numpy()[keep]
    t=y[keep]
    cm=confusion_matrix(t,p>=.57,labels=[0,1])
    rng=np.random.default_rng(20261224)
    idx=rng.integers(len(p),size=(2000,len(p)))
    auc=[roc_auc_score(t[j],p[j]) for j in idx if t[j].min()!=t[j].max()]
    print('exclude >=',cutoff,'n',len(p),'events',t.sum(),'cm',cm.tolist(),'auc',round(roc_auc_score(t,p),4),
          '95%',np.quantile(auc,[.025,.975]).round(4),'acc',round(cm.trace()/len(p),4),'brier',round(brier_score_loss(t,p),4),'mean P',round(p.mean(),4))

# Historical control only; not part of the public sample.
original=pd.read_csv(BASE.parent/'External Verification00.csv')
for title,inputs in [('historical complete',original),('historical masked',original[features].reindex(columns=frozen.RAW_FEATURES))]:
    v=frozen.predict(inputs)
    print(title,'auc',roc_auc_score(original.Result,v.probability),'acc',(original.Result==v.prediction).mean(),'brier',brier_score_loss(original.Result,v.probability))
