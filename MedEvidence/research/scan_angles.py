"""Paired synthetic OCR experiment. Only generated reports enter the optional cache."""
import csv, json, sys, tempfile
from collections import Counter
from pathlib import Path
import cv2
import numpy as np
from playwright.sync_api import sync_playwright
from scan_suite import cases, report, style, out, fields, labs, ALTERNATE, cbc, chem
import local_scan as scan
from scan_alignment_trial import parse_aligned

def coordinates(tab):
    # Ground truth from the rendered HTML, independent of the OCR boxes.
    return tab.locator("td:nth-child(3)").evaluate_all("""cells=>cells.map(cell=>{
        const b=cell.getBoundingClientRect()
        return [b.x+b.width/2,b.y+b.height/2]
    })""")

def inputs(positions=None):
    for code,(_,truth) in cases.items():
        yield code,0,(out/(code+'.png')).read_bytes(),1,truth
    for page,truth in enumerate([cbc,chem],1):
        yield '08-page'+str(page),0,(out/'08-pages.pdf').read_bytes(),page,truth
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        tab=browser.new_page()
        # Same template, margins and font across both directions. No answers sent to OCR.
        for code in ['02-chem','03-dual','05-limits','01-cbc','04-ifx']:
            title,truth=cases[code]
            width=1880 if code=='03-dual' else 1160
            tab.set_viewport_size(dict(width=width+110,height=1750))
            for angle in [-2,2,-1,1,-4,4]:
                css=f'body{{padding:55px}}article{{transform:rotate({angle}deg)}}'
                tab.set_content(style+'<style>'+css+'</style>'+report(code,title,truth))
                if positions is not None:
                    label=code
                    positions[label,angle]=coordinates(tab)
                    continue
                raw=tab.screenshot(clip=dict(x=0,y=0,width=width+110,height=tab.evaluate("document.querySelector('article').offsetHeight")+110))
                yield code,angle,raw,1,truth
        # Separate challenge set, new row order, values, font, column proportions and angles.
        tab.set_viewport_size(dict(width=1420,height=1600))
        panel=[dict(chem[i],value=v) for i,v in [(9,'82'),(1,'71.5'),(0,'39.6'),(2,'31.9'),(10,'351'),(11,'4.25'),(5,'28'),(4,'36'),(3,'25'),(12,'2.38'),(13,'142'),(14,'3.86'),(15,'101')]]
        for variant in ['alt','edge']:
            truth=panel if variant=='alt' else panel[:5]+cases['05-limits'][1]+panel[-3:]
            for angle in [0,-1.5,1.5,-3,3]:
                css=f'body{{padding:65px;font:23px Calibri,Microsoft YaHei}}article{{transform:rotate({angle}deg)}}td{{padding:9px 6px}}'
                content=report('10','复测 · 仅合成数据',truth).replace('width:30%','width:25%').replace('width:18%','width:23%')
                tab.set_content(style+'<style>'+css+'</style>'+content)
                if positions is not None:
                    label='challenge-'+variant
                    positions[label,angle]=coordinates(tab)
                    continue
                raw=tab.screenshot(clip=dict(x=0,y=0,width=1420,height=tab.evaluate("document.querySelector('article').offsetHeight")+130))
                yield 'challenge-'+variant,angle,raw,1,truth
        browser.close()

def collect():
    for code,angle,raw,page,truth in inputs():
        image,_=scan.decode(raw,page)
        arr=cv2.cvtColor(np.array(image),cv2.COLOR_RGB2BGR)
        sharp=cv2.Laplacian(cv2.cvtColor(arr,cv2.COLOR_BGR2GRAY),cv2.CV_64F).var()
        boxes=[]
        if min(image.size)>=320 and sharp>=28:
            boxes,_=scan.engine()(arr)
        print(code,angle,len(boxes or []),flush=True)
        yield code,angle,image.width,image.height,boxes or [],truth

def score(rows,truth):
    allowed=[r for r in rows if not r['warnings']]
    counts=Counter(r['key'] for r in truth)
    found=Counter(r['key'] for r in rows)
    correct=refs=0
    errors=[]
    for r in allowed:
        k=r['key']
        if counts[k]!=1 or found[k]!=1:
            errors.append(k+' duplicate/unknown')
            continue
        ans=next(v for v in truth if v['key']==k)
        if ans['value'][0] in '<>' or float(ans['value'])!=float(r['value']) or ans['unit']!=r['unit']:
            errors.append(k+' value/unit')
            continue
        correct+=1
        if r['interval']:
            if list(map(float,r['interval']))!=list(map(float,ans['interval'])):errors.append(k+' interval')
            else:refs+=1
    return [len(rows),correct,refs,len(errors),' | '.join(errors)]

def check_position(rows,slope,w,h,truth,centers):
    # Inverse of the trial's vertical shear. Only check uniquely identified, selectable items.
    checked=missed=0
    for r in rows:
        if r['warnings']:continue
        ids=[i for i,v in enumerate(truth) if v['key']==r['key']]
        if len(ids)!=1:continue
        x,y=centers[ids[0]]
        dy=slope*(x-w/2)
        checked+=1
        if not (r.get('left',0)*w<=x<=r.get('right',1)*w and r['top']*h+dy<=y<=r['bottom']*h+dy):
            missed+=1
    return checked,missed

def compare(entries):
    stats=[]
    positions={}
    list(inputs(positions))
    for code,angle,w,h,boxes,truth in entries:
        old=scan.parse(boxes,fields,labs,ALTERNATE,h,w)
        new,slope=parse_aligned(boxes,fields,labs,ALTERNATE,h,w)
        a,b=score(old,truth),score(new,truth)
        geometry=check_position(new,slope,w,h,truth,positions[code,angle]) if (code,angle) in positions else ('','')
        stats.append([code,angle,len(truth),round(slope,5),*a,*b,*geometry])
        print(code,angle,round(slope,4),a,b)
    with (out/'angles.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        labels=['候选行','可选且值与单位正确','正确区间','错误数','错误项']
        writer.writerow(['样本','附加角度','原单行数','采用斜率']+[v+k for v in ['原版','校正'] for k in labels]+['原图定位核对数','原图定位未覆盖'])
        writer.writerows(stats)
    if any(row[12] or row[-1] for row in stats):raise SystemExit('Review incorrect candidates before enabling')

if __name__=='__main__':
    if '--collect' in sys.argv:
        cache=Path(tempfile.mkdtemp(prefix='med-synthetic-'))/'boxes.json'
        print(cache,flush=True)
        data=list(collect())
        cache.write_text(json.dumps(data,default=float),encoding='utf8')
    elif '--replay' in sys.argv:
        data=json.loads(Path(sys.argv[2]).read_text(encoding='utf8'))
    else:data=collect()
    compare(data)

