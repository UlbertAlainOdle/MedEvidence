"""Loopback-only, in-memory research workstation."""
import csv,json,math,sys,webbrowser,os
from pathlib import Path
from flask import Flask, request, jsonify, abort
import pandas as pd
import numpy as np
import xgboost as xgb
from research.reference import egfr, fib4, hb_grade, gfr_category
from decimal import Decimal
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'paper_run'))
import predict as p
from research.extended import audit
from research import population
from research.combined import analyze,catalog
from research import domain

app=Flask(__name__,static_folder='ui',static_url_path='/ui')
app.config.update(MAX_CONTENT_LENGTH=12*1024*1024)
groups=xgb.XGBClassifier()
groups.load_model(BASE/'models/strata.ubj')
groups.set_params(device='cpu')
cut=json.loads((BASE/'models/strata.json').read_text())['threshold']
with (BASE/'docs/fields.csv').open(encoding='utf-8-sig') as f:
    fields={v['id']:v for v in csv.DictReader(f)}
labs=p.RAW_FEATURES[1:]+['ast','alt']
with (BASE/'docs/routine.csv').open(encoding='utf-8-sig') as f:
    additions=list(csv.DictReader(f))
assert not set(fields).intersection(row['id'] for row in additions)
for row in additions:
    fields[row['id']]=row
    labs.append(row['id'])
names={k:fields[k]['label'] for k in fields}
names.update(NI_Index='白蛋白与炎症组合指数',UA_Cr='尿酸与肌酐比值')
bounds=p.pipeline['winsorizer'].percentiles_
limits=json.loads((BASE/'models/development_limits.json').read_text())
assert set(limits)==set(p.RAW_FEATURES[1:])

def coverage(data):
    summary=[]
    for k,(lo,hi) in limits.items():
        value=data[k]
        lower,upper=map(float,bounds[k])
        used=min(max(value,lower),upper)
        if used!=value or not lo<=value<=hi:
            summary.append(dict(id=k,value=value,used=used,outside=not lo<=value<=hi,
                                side='low' if value<lower else 'high'))
    return summary

def infer(d):
    x=pd.DataFrame([[float(d[k]) for k in p.RAW_FEATURES]],columns=p.RAW_FEATURES)
    z=pd.DataFrame(p.pipeline.transform(x),columns=p.columns)[p.features]
    prob=float(p.model.predict_proba(z)[0,1])
    strat=float(groups.predict_proba(z)[0,1])
    sh=p.model.get_booster().predict(xgb.DMatrix(z),pred_contribs=True)[0].astype(float)
    if abs(1/(1+math.exp(-sum(sh)))-prob)>1e-5:
        raise ValueError('contribution check failed')
    parts=sorted([(' × '.join(names[j] for j in k.split()),float(v)) for k,v in zip(p.features,sh)],key=lambda a:-abs(a[1]))
    return dict(prob=prob,strat=strat,high=strat>=cut,positive=prob>=p.THRESHOLD,
                cutoff=cut,parts=parts,base=float(sh[-1]))

@app.before_request
def local():
    if request.host.split(':')[0]!='127.0.0.1': abort(403)
    if request.method=='POST' and (request.headers.get('Origin')!='http://'+request.host or (not request.is_json and not (request.path=='/scan' and request.mimetype=='application/octet-stream'))): abort(403)

@app.after_request
def secure(resp):
    resp.headers.update({'Cache-Control':'no-store','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer',
      'Content-Security-Policy':"default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"})
    return resp

@app.post('/scan')
def scan():
    if request.mimetype!='application/octet-stream': abort(415)
    try:
        from local_scan import recognize
        return jsonify(recognize(request.get_data(cache=False),int(request.args.get('page','1')),fields,labs,ALTERNATE))
    except ImportError:
        return jsonify(error='缺少本地识别依赖，请使用手动录入。'),503
    except Exception:
        return jsonify(error='无法读取此页，请使用清晰的 JPG、PNG 或未加密 PDF。'),400

@app.get('/favicon.ico')
def icon():
    return '',204

@app.get('/')
def index():
    return app.send_static_file('index.html')
@app.get('/domain-results')
def domain_results():
    return jsonify(json.loads((BASE/'docs/domain-results.json').read_text(encoding='utf8')))

@app.get('/stability-results')
def stability_results():
    return jsonify(json.loads((BASE/'docs/stability-results.json').read_text(encoding='utf8')))

@app.get('/regions')
def regions():
    return jsonify(groups=population.GROUPS,review=sorted(population.REVIEW))

@app.get('/rules')
def rules():
    return jsonify(catalog())

@app.get('/fields')
def spec():
    return jsonify([[k,names[k],fields[k]['unit_or_codes'],fields[k].get('abbr'),fields[k].get('group'),k in p.RAW_FEATURES] for k in labs])

def numeric(v):
    if type(v) not in (int,float) or not 0<=v<=1e7: raise ValueError
    return v

# Convert only from a user-specified unit. Reference limits use the same unit.
ALTERNATE = {'Cr0': ('mg/dL', '88.4'), 'HB0': ('g/dL', '10'),
             'ALB0': ('g/dL', '10'), 'CRP0': ('mg/dL', '10')}

def evaluate(payload):
    d=payload['data']
    active=payload['modules']
    if not isinstance(d,dict) or not isinstance(active,list) or not active or not set(active)<=set('IKLHR'): raise ValueError
    if payload.get('confirmed') is not True: raise ValueError
    d=d.copy()
    notes=[]
    units=payload.get('units',{})
    converted={}
    for k in labs:
        if k not in d: continue
        native=fields[k]['unit_or_codes']
        u=units[k]
        if u!=native:
            if k not in ALTERNATE or u!=ALTERNATE[k][0]: raise ValueError
            factor=Decimal(ALTERNATE[k][1])
            converted[k]=float(Decimal(str(numeric(d[k])))*factor)

    for k in labs+['age','altitude']:
        if k in d:
            numeric(d[k])
            if k in labs and fields[k]['unit_or_codes']=='%' and d[k]>100:
                raise ValueError
            if d[k]==0 and k in ('HB0','ALB0','Cr0','Ca0','PLT0','alt','age'): raise ValueError
    if 'age' in d and (type(d['age'])!=int or not 1<=d['age']<=120): raise ValueError
    for k,pair in payload.get('ranges',{}).items():
        if k not in labs or k not in d or not isinstance(pair,list) or len(pair)!=2: raise ValueError
        lo,hi=[numeric(x) if x is not None else None for x in pair]
        if lo is None and hi is None: raise ValueError
        if lo is not None and hi is not None and lo>=hi: raise ValueError
        if lo is not None and d[k]<lo: notes.append([k,'偏低'])
        if hi is not None and d[k]>hi: notes.append([k,'偏高'])
    d.update(converted)
    out={'converted':converted,'notes':notes,'results':{},'blocked':{}}
    problems=[]
    affected=set()
    def conflict(keys, message):
        affected.update(keys)
        problems.append(message)
    if 'wbc' in d and any(d[k]>d['wbc'] for k in ('neu','Lyn0','M0','eos','bas') if k in d):
        conflict(['M0','Lyn0','neu','eos'],'白细胞分类绝对计数超过白细胞总数，请核对绝对值与百分比。')
    if 'tbil' in d and any(d[k]>d['tbil'] for k in ('DBIL0','IBIL0') if k in d):
        conflict(['DBIL0','IBIL0','tbil'],'胆红素分量超过总胆红素，请核对同批标本和单位。')
    if 'tp' in d and 'ALB0' in d and d['ALB0']>d['tp']:
        conflict(['ALB0','glob','tp'],'白蛋白超过总蛋白，请核对单位及结果。')
    if 'tp' in d and 'glob' in d and d['glob']>=d['tp']:
        conflict(['tp','glob'],'球蛋白不低于总蛋白，请复核数据。')
    if 'tc' in d and 'hdl' in d and d['hdl']>d['tc']:
        conflict([],'高密度脂蛋白胆固醇超过总胆固醇，请复核原单。')
    if 'ldl' in d and 'tc' in d and d['ldl']>d['tc']:
        conflict([],'低密度脂蛋白胆固醇超过总胆固醇，请核对。')
    for keys,message in audit(d):
        conflict(keys,message)
        if set(keys)&{'mch','mchc','mcv'}:
            affected.update(['HB0','mcv'])
    out['problems']=problems
    out['review_fields']=sorted(affected)
    if 'R' in active and not set(labs).intersection(d): raise ValueError
    for m in active:
        if m=='R': continue
        if (m=='I' and affected.intersection(p.RAW_FEATURES)) or (m=='H' and 'HB0' in affected):
            out['blocked'][m]='输入之间存在矛盾，需返回核对'
            continue
        try:
            if m=='I':
                if d.get('ifx')!='yes' or not 11<=d['age']<=59 or d.get('Perianal') not in ('0','1'):
                    raise ValueError
                clips=[names[k] for k in p.RAW_FEATURES if not bounds[k][0]<=float(d[k])<=bounds[k][1]]
                out['clips']=clips
                out['coverage']=coverage(d)
                out['domain']=domain.describe(d)
                if clips and payload.get('reviewed') is not True:
                    out['blocked'][m]='请核对可能被模型截断的原值及单位'
                    continue
                val=infer(d)
            elif m=='K':
                val=egfr(d['age'],d['sex'],d['Cr0'],renal_ok=d.get('renal')=='yes')
                val=(*val,*gfr_category(val[0]))
            elif m=='L':
                val=fib4(d['age'],d['ast'],d['alt'],d['PLT0'],fatty_liver_path=d.get('liver')=='yes',acute=False if d.get('liver')=='yes' else None)
            else:
                ok=d.get('hb')=='yes'
                val=hb_grade(d['age'],d['sex'],d['HB0'],pregnant=False if ok else None,smoking=False if ok else None,
                             altitude_m=d['altitude'],adjusted=False if ok else None)
            out['results'][m]=val
        except (KeyError,ValueError,TypeError):
            out['blocked'][m]='缺少必要输入或不符合本版研究条件'
    checked=payload.get('checked',[])
    excluded=payload.get('excluded',[])
    if not isinstance(excluded,list) or not all(isinstance(k,str) for k in excluded): raise ValueError
    if not isinstance(checked,list) or any(k in excluded for k in checked): raise ValueError
    if d.get('smoke')=='yes' and d.get('hb')=='yes' and 'H' in active:
        out['results'].pop('H',None)
        out['blocked']['H']='吸烟史与 Hb 适用条件不一致，需核对'

    out['combined']=analyze({k:v for k,v in d.items() if k not in affected},payload.get('ranges',{}),checked,out['results'])
    if excluded:
        out['combined']=[item for item in out['combined'] if item['id'] not in excluded]
    out['population']=population.describe(d,out,checked)
    out['pending']=[k for k in checked if k not in {v['id'] for v in out['combined']}]
    return out

@app.post('/evaluate')
def assess():
    if not request.content_length or request.content_length>32000: abort(413)
    try: return jsonify(evaluate(request.get_json()))
    except (KeyError,ValueError,TypeError,OverflowError,AttributeError):
        return jsonify(error='请核对数值、单位、年龄、血压、病史、参考上下限和确认状态。双侧区间下限须小于上限，百分数不得超过 100。'),400

if __name__=='__main__':
    from werkzeug.serving import make_server
    server=make_server('127.0.0.1',int(os.getenv('MED_PORT','17836')),app)
    url='http://127.0.0.1:'+str(server.server_port)
    print(url,flush=True)
    if '--no-browser' not in sys.argv: webbrowser.open(url)
    server.serve_forever()

