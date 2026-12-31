"""Post-prediction evaluation. No model fitting, outcome imputation or threshold tuning."""
import numpy as np


def score(y, p, threshold, curves=False):
    order = np.argsort(-p)
    outcome, prob = y[order], p[order]
    hits = np.cumsum(outcome)
    ends = np.r_[prob[1:] != prob[:-1], True]
    tp = hits[ends]
    fp = np.arange(1, len(p)+1)[ends] - tp
    recall = np.r_[0., tp/y.sum()]
    fpr = np.r_[0., fp/(len(y)-y.sum())]
    precision = np.r_[1., tp/(tp+fp)]
    pred = p >= threshold
    stats = dict(auc=float(np.sum(np.diff(fpr)*(recall[:-1]+recall[1:])/2)),
                 ap=float(np.sum(np.diff(recall)*precision[1:])),
                 brier=float(np.mean((p-y)**2)), accuracy=float(np.mean(pred==y)),
                 sensitivity=float(pred[y==1].mean()), specificity=float((~pred[y==0]).mean()))
    if not curves:
        return stats
    return stats, dict(roc=list(zip(fpr.tolist(),recall.tolist())),
                       pr=list(zip(recall.tolist(),precision.tolist())))


def validate_cohort(body, threshold):
    rows=body['pairs']
    if not isinstance(rows,list) or not 1<=len(rows)<=500:
        raise ValueError('需要 1 至 500 个配对结果。')
    for row in rows:
        if not isinstance(row,list) or len(row)!=2 or type(row[0]) not in (float,int) or not 0<=row[0]<=1 or type(row[1]) is not int or row[1] not in (0,1):
            raise ValueError('请核对预测概率和二元结局。')
    p,y=np.array(rows,dtype=float).T
    pos=np.where(y==1)[0]
    neg=np.where(y==0)[0]
    if not len(pos) or not len(neg):
        raise ValueError('配对结果仅有一类结局，无法比较两类。请保留预测并补充另一类结局后重试。')
    stats,curves=score(y,p,threshold,True)
    rng=np.random.default_rng(124353)
    estimates=[]
    for _ in range(1000):
        idx=np.r_[rng.choice(pos,len(pos)),rng.choice(neg,len(neg))]
        estimates.append(list(score(y[idx],p[idx],threshold).values()))
    ci=np.percentile(estimates,[2.5,97.5],axis=0).T.tolist()
    bins=[]
    for i in range(5):
        mask=(p>=i/5)&((p<(i+1)/5) if i<4 else (p<=1))
        if mask.any():
            bins.append(dict(bin=i,n=int(mask.sum()),predicted=float(p[mask].mean()),observed=float(y[mask].mean())))
    predicted=p>=threshold
    return dict(n=len(y),positive=len(pos),threshold=float(threshold),metrics=stats,
                intervals=dict(zip(stats,ci)),curves=curves,calibration=bins,
                confusion=dict(tp=int(predicted[pos].sum()),fn=int((~predicted[pos]).sum()),
                               fp=int(predicted[neg].sum()),tn=int((~predicted[neg]).sum())),
                method='按结局分层重采样 1000 次，固定类别人数，95% 百分位区间，种子 124353。AP 按完整召回率阶梯求和。')
