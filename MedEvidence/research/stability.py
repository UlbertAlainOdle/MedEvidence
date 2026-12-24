"""Conditional stability replay. Writes aggregate metrics only; requires XGBoost CUDA."""
from pathlib import Path
import sys,json
import pandas as pd
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
import xgboost as xgb
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from research.evaluate_domain import p,assoc,stats
from research.domain import reference
import reproduce_best_model0 as training

def design(d):
    x=d[p.RAW_FEATURES].astype(float)
    return pd.DataFrame(p.pipeline.transform(x),columns=p.columns)[p.features]

def sample(y,rng):
    blocks=[np.flatnonzero(y==j) for j in (0,1)]
    return np.sort(np.concatenate([rng.choice(g,size=len(g),replace=True) for g in blocks]))

def variations(probs,baseline):
    sd=probs.std(axis=0,ddof=1)
    width=np.diff(np.quantile(probs,[.05,.95],axis=0),axis=0)[0]
    flip=((probs>=.57)!=(baseline>=.57)).mean(axis=0)
    return sd,width,flip

def quantiles(a):
    return np.round(np.quantile(a,[.25,.5,.75]),5).tolist()

def corr(a,b):
    return round(float(spearmanr(a,b).statistic),4)

def evaluate(frame,base,probs,seeds,seed):
    sd,width,flip=variations(probs,base)
    rsd,_,rflip=variations(seeds,base)
    knn,mahal=reference().score(frame).T
    margin=-np.abs(base-.57)
    y=frame.Result.to_numpy()
    loss=(base-y)**2
    err=(base>=.57)!=y
    n=len(y)
    idx=np.vstack([np.arange(n),np.random.default_rng(seed).integers(0,n,(2000,n))])
    out=dict(n=n,sd=quantiles(sd),width=quantiles(width),flip=quantiles(flip),
             seed_sd=quantiles(rsd),seed_flip=quantiles(rflip),methods={},bands=[])
    for key,v in dict(margin=margin,knn=knn,mahal=mahal,sd=sd,flip=flip).items():
        rho,auc=assoc(v[idx],loss[idx],err[idx])
        assert np.isclose(auc[0],roc_auc_score(err,v))
        if key=='margin': ref=auc
        out['methods'][key]=dict(auc=stats(auc),delta=stats(auc-ref),rho=stats(rho),
            sd=corr(v,sd),flip=corr(v,flip))
    for mask in [margin>=-.10,margin<-.10]:
        out['bands'].append(dict(n=int(mask.sum()),flip=quantiles(flip[mask]) if mask.sum()>=5 else None))
    return out

def main():
    reference()
    train=pd.read_csv(BASE.parent/'train_split.csv')
    x=design(train)
    y=train.Result.to_numpy()
    assert np.bincount(y).tolist()==[45,61]
    frames=[pd.read_csv(BASE.parent/name) for name in ['test_split.csv','External Verification00.csv']]
    z=pd.concat([design(f) for f in frames],ignore_index=True)
    baseline=p.model.predict_proba(z)[:,1].astype(float)
    def fit(idx,seed=None):
        model=xgb.XGBClassifier(**training.BEST_PARAMS,**training._gpu_params(),random_state=seed)
        model.fit(x.iloc[idx].reset_index(drop=True),y[idx])
        if 'cuda' not in json.loads(model.get_booster().save_config())['learner']['generic_param']['device']:
            raise RuntimeError('CUDA required for parity')
        model.set_params(device='cpu')
        return model.predict_proba(z)[:,1].astype(float)
    allrows=np.arange(len(y))
    np.testing.assert_allclose(fit(allrows),baseline,rtol=0,atol=1e-7)
    rng=np.random.default_rng(20260701)
    probs=np.stack([fit(sample(y,rng)) for _ in range(200)])
    seeds=np.stack([fit(allrows,j) for j in range(1,31)])
    out={}
    for j,(name,part) in enumerate([('内部留出',slice(0,26)),('外部验证',slice(26,None))]):
        out[name]=evaluate(frames[j],baseline[part],probs[:,part],seeds[:,part],91+j)
    (BASE/'docs/stability-results.json').write_text(json.dumps(out,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf8')
    print('Control, 200 resamples and 30 seed fits complete.')

if __name__=='__main__':main()
