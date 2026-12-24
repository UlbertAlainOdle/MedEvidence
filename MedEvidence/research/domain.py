"""Exploratory IFX applicability. No patient-level artifacts or labels."""
from functools import lru_cache
from pathlib import Path
from hashlib import sha256
from io import BytesIO
import numpy as np
import pandas as pd
from sklearn.covariance import LedoitWolf

TRAIN = Path(__file__).resolve().parents[2] / 'train_split.csv'
DIGEST = 'bf942a1b9d7e3287d5117a9e0e3822224c76617366b3bf4983369b8087d3a6ba'
KEYS = ('Perianal','M0','Lyn0','PLT0','HB0','ESR0','CRP0','GGT0','IBIL0','DBIL0','ALB0','Ca0','Cr0','UA0')
K = 5

def matrix(frame):
    a=frame.loc[:,list(KEYS)].to_numpy(dtype=float)
    if not np.isfinite(a).all() or (a<0).any() or not np.isin(a[:,0],[0,1]).all():
        raise ValueError('incomplete or invalid inputs')
    return a

def scale(train):
    q,m,t=np.percentile(train[:,1:],[25,50,75],axis=0)
    if (t<=q).any():
        raise ValueError('degenerate development feature')
    return m,t-q

def transform(a,m,s):
    return np.column_stack((a[:,0],np.arcsinh((a[:,1:]-m)/s)))

class Fold:
    def __init__(self,train):
        self.center,self.spread=scale(train)
        self.z=transform(train,self.center,self.spread)
        model=LedoitWolf().fit(self.z)
        self.mean=model.location_
        self.precision=model.precision_

    def distances(self,x):
        z=transform(x,self.center,self.spread)
        local=np.linalg.norm(z[:,None,:]-self.z,axis=2)
        near=np.partition(local,K-1,axis=1)[:,:K].mean(axis=1)
        delta=z-self.mean
        sq=np.einsum('ij,jk,ik->i',delta,self.precision,delta)
        return np.column_stack((near,np.sqrt(np.maximum(0,sq))))

class Domain:
    def __init__(self,train):
        x=matrix(train)
        if len(x)!=106: raise ValueError('development size')
        self.full=Fold(x)
        self.folds=[]
        for i in range(len(x)):
            model=Fold(np.delete(x,i,axis=0))
            self.folds.append((model,model.distances(x[i:i+1])))
    def score(self,frame):
        x=matrix(frame)
        wins=np.zeros((len(x),2))
        for model,ref in self.folds:
            delta=model.distances(x)-ref
            ties=np.isclose(delta,0,rtol=0,atol=1e-12)
            wins+=np.where(ties,.5,delta>0)
        return wins*(100/len(self.folds))
    def describe(self,data):
        frame=pd.DataFrame([{k:data[k] for k in KEYS}])
        near,mahal=self.score(frame)[0]
        f=self.full
        z=transform(matrix(frame),f.center,f.spread)
        diff=(f.z-z)**2
        nearest=np.argsort(diff.sum(axis=1),kind='stable')[:K]
        parts=diff[nearest].mean(axis=0)
        top=[KEYS[i] for i in np.argsort(-parts,kind='stable')[:3] if parts[i]>0]
        return dict(available=True,knn=round(float(near),1),mahal=round(float(mahal),1),top=top,n=len(self.folds))

def load_reference(path):
    raw=path.read_bytes()
    if sha256(raw).hexdigest()!=DIGEST: raise ValueError('development fingerprint mismatch')
    return Domain(pd.read_csv(BytesIO(raw),usecols=list(KEYS)))

@lru_cache(maxsize=1)
def reference():
    return load_reference(TRAIN)

def describe(data):
    try:
        return reference().describe(data)
    except (KeyError,ValueError,OSError,np.linalg.LinAlgError,TypeError):
        return dict(available=False)
