"""Read-only replay. Only aggregate, fixed protocol results are written."""
import sys, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score
BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE))
from research.domain import reference,KEYS
sys.path.insert(0,str(BASE.parent/'paper_run'))
import predict as p

NAMES={'knn':'5 近邻','mahal':'收缩马氏','clip':'截断项数','margin':'接近分类阈值'}
def assoc(s,loss,error):
    r=rankdata(s,axis=1)
    t=rankdata(loss,axis=1)
    a=r-r.mean(axis=1,keepdims=True)
    b=t-t.mean(axis=1,keepdims=True)
    pos=error.sum(axis=1)
    neg=s.shape[1]-pos
    with np.errstate(divide='ignore',invalid='ignore'):
        rho=(a*b).sum(axis=1)/np.sqrt((a*a).sum(axis=1)*(b*b).sum(axis=1))
        auc=((r*error).sum(axis=1)-pos*(pos+1)/2)/(pos*neg)
    return rho,auc

def stats(values):
    valid=values[1:][np.isfinite(values[1:])]
    return dict(value=round(float(values[0]),4) if np.isfinite(values[0]) else None,
        ci=[round(float(x),4) for x in np.percentile(valid,[2.5,97.5])] if len(valid) else None,
        valid=len(valid))

def analyze(file,seed):
    data=pd.read_csv(BASE.parent/file)
    y=data.Result.to_numpy()
    prob=p.predict(data).probability.to_numpy().astype(float)
    loss=(prob-y)**2
    error=(prob>=.57)!=y
    n=len(y)
    scores=reference().score(data)
    bounds=p.pipeline['winsorizer'].percentiles_
    count=sum((~data[k].between(*bounds[k])).astype(int).to_numpy() for k in KEYS[1:])
    methods={'knn':scores[:,0],'mahal':scores[:,1],'clip':count,'margin':-abs(prob-.57)}
    indices=np.vstack((np.arange(n),np.random.default_rng(seed).integers(0,n,(2000,n))))
    def performance(mask):
        size=int(mask.sum())
        return dict(n=size,errors=int(error[mask].sum()) if size>=5 else None,
            brier=round(float(loss[mask].mean()),4) if size>=5 else None)
    res=dict(n=n,errors=int(error.sum()),brier=round(float(loss.mean()),4),methods={})
    for key,s in methods.items():
        rho,auc=assoc(s[indices],loss[indices],error[indices])
        assert np.isclose(auc[0],roc_auc_score(error,s))
        curve=[]
        for q in (100,90,80,70):
            cut=np.sort(s)[(q*n+99)//100-1]
            curve.append(dict(target=q,**performance(s<=cut)))
        res['methods'][key]=dict(rho=stats(rho),auc=stats(auc),curve=curve)
        if key in ('knn','mahal'):
            res['methods'][key]['bands']=[performance(s<90),performance(s>=90)]
    return res

def estimate(s):
    return f"{s['value']:.3f} [{s['ci'][0]:.3f}, {s['ci'][1]:.3f}]"

if __name__=='__main__':
    assert tuple(p.RAW_FEATURES)==KEYS
    out={'内部留出':analyze('test_split.csv',20261),'外部验证':analyze('External Verification00.csv',20262)}
    lines=['# IFX 多变量偏离与预测误差 · 探索性回放','',
        '[方法及限制](domain.md) · [汇总数据](domain-results.json) · [重算代码](../research/evaluate_domain.py)','',
        '区间采用 2000 次病例 bootstrap。相关系数越接近正 1，偏离与误差同向变化越明显。错误识别 AUC 衡量识别分错病例的能力，与论文预测愈合的 AUC 是两个不同任务。']
    for cohort,r in out.items():
        lines.extend(['',f"## {cohort} · {r['n']} 例，分类错误 {r['errors']} 例，Brier {r['brier']}",'',
            '| 参照 | 与 Brier 损失的相关性 [95% 区间] | 错误识别 AUC [95% 区间] |','|---|---|---|'])
        for k,v in r['methods'].items():
            lines.append(f"| {NAMES[k]} | {estimate(v['rho'])} | {estimate(v['auc'])} |")
        lines+=['','### 不同保留比例下的表现','','| 方法 | 目标覆盖率 | 实际保留 | 分类错误 | 错误率 | Brier |','|---|---:|---:|---:|---:|---:|']
        for k,v in r['methods'].items():
            for c in v['curve']:
                lines.append(f"| {NAMES[k]} | {c['target']}% | {c['n']} | {c['errors']} | {c['errors']/c['n']:.1%} | {c['brier']} |")
        lines+=['','### 按开发参照 P90 描述分组','','| 方法 | 分组 | 人数 | 错误数 | Brier |','|---|---|---:|---:|---:|']
        for k in ['knn','mahal']:
            for band,c in zip(['低于 P90','达到或超过 P90'],r['methods'][k]['bands']):
                perf=f"{c['errors']} | {c['brier']}" if c['n']>=5 else '— | —'
                lines.append(f"| {NAMES[k]} | {band} | {c['n']} | {perf} |")
    (BASE/'docs/domain-results.json').write_text(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    (BASE/'docs/domain-results.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
