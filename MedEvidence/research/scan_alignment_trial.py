import re
import numpy as np
from local_scan import parse,norm

def header_slope(boxes,width):
    """Estimate a common baseline from explicit, well-separated table headings."""
    anchors={'项目':'item','项目名称':'item','检验项目':'item','ITEM':'item',
             '结果':'value','检验结果':'value','检测结果':'value','RESULT':'value',
             '单位':'unit','UNIT':'unit','参考范围':'ref','参考区间':'ref',
             '参考值':'ref','REFERENCE':'ref','名称':'name','提示':'flag'}
    points=[]
    for box,text,confidence in boxes:
        key=anchors.get(norm(text))
        if not key or confidence<.92:continue
        xx,yy=zip(*box)
        points.append((sum(xx)/4,sum(yy)/4,max(yy)-min(yy),key))
    if len(points)<4:return 0.
    points.sort()
    keys=[p[3] for p in points]
    if not 1<=keys.count('item')<=2:return 0.
    if any(keys.count(k)!=keys.count('item') for k in ('value','unit','ref')):return 0.
    if [k for k in keys if k in ('item','value','unit','ref')]!=['item','value','unit','ref']*keys.count('item'):return 0.
    x,y,h,_=zip(*points)
    if max(x)-min(x)<.55*width:return 0.
    slope,intercept=np.polyfit(x,y,1)
    if not .008<=abs(slope)<=.08:return 0.
    if any(abs(v-slope*u-intercept)>.23*size for u,v,size,_ in points):return 0.
    # Independently pair the result and unit columns by vertical proximity,
    # before any shear. A tilted header alone cannot authorize re-grouping.
    for value,unit in zip([p for p in points if p[3]=='value'],[p for p in points if p[3]=='unit']):
        gap=unit[0]-value[0]
        if gap<=0:return None
        values=[];units=[]
        for box,text,confidence in boxes:
            if confidence<.92:continue
            xx,yy=zip(*box)
            u,v=sum(xx)/4,sum(yy)/4
            if v<=slope*u+intercept+max(h):continue
            if abs(u-value[0])<gap*.32 and re.fullmatch(r'\d+(?:[.]\d+)?',text.strip()):
                values.append((u,v))
            if abs(u-unit[0])<gap*.32 and re.search(r'[a-zA-Z%]',text):
                units.append((u,v))
        if len(units)<2:return None
        slopes=[]
        for u,v in values:
            near=sorted(units,key=lambda p:abs(p[1]-v))
            a,b=near[0]
            if abs(b-v)>.85*np.median(h) or abs(near[1][1]-v)-abs(b-v)<.15*np.median(h):continue
            slopes.append((b-v)/(a-u))
        if len(slopes)<2:return None
        observed=float(np.median(slopes))
        if observed*slope<=0 or abs(observed-slope)>max(.012,.45*abs(slope)):return None
    return float(slope)

def parse_aligned(boxes,fields,labs,alternate,height,width):
    slope=header_slope(boxes,width)
    baseline=parse(boxes,fields,labs,alternate,height,width)
    def suspend():
        for row in baseline:
            row.update(value='',interval=None)
            row['warnings'].append('表头与正文方向或行归属不确定')
        return baseline,0.
    if slope is None:return suspend()
    if not slope:return baseline,0.
    adjusted=[]
    for box,text,confidence in boxes:
        center=sum(pt[0] for pt in box)/4
        adjusted.append(([[x,y-slope*(center-width/2)] for x,y in box],text,confidence))
    rows=parse(adjusted,fields,labs,alternate,height,width)
    if sum(not r['warnings'] for r in rows)<2:return suspend()
    for raw in baseline:
        if raw['warnings']:continue
        same=[r for r in rows if r['key']==raw['key'] and not r['warnings']]
        if len(same)!=1:return suspend()
        candidate=same[0]
        if (candidate['value'],candidate['unit'])!=(raw['value'],raw['unit']):return suspend()
        if raw['interval'] and candidate['interval']!=raw['interval']:return suspend()
    return rows,slope

