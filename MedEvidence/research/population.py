"""Regional context only. Never infer ancestry or adjust an individual probability."""
import json
from pathlib import Path

GROUPS=json.loads(Path(__file__).with_name('regions.json').read_text(encoding='utf8'))
REGIONS={code:name for _,entries in GROUPS for code,name in entries}
REGIONS['other']='其他非北美地区'  # legacy input
UNRESOLVED={'multi','unspecified'}
# No automated mapping for other North American jurisdictions or indeterminate locations.
REVIEW=UNRESOLVED|set('mx bm gl pm bz cr sv gt hn ni pa ai ag aw bs bb bq vg ky cu cw dm do gd gp ht jm mq ms pr bl kn lc mf vc sx tt tc vi aq bv hm tf um'.split())
REGIONS['js']='中国 · 华东（江苏）'  # legacy
CHINA={k for k in REGIONS if k.startswith('cn_')}|{'cn','js','hk','mo','tw'}
CONTINENT={code:('南美洲' if group.endswith('南美洲') else '北美洲') if group.startswith('美洲 · ') else group.split(' · ')[0] for group,entries in GROUPS for code,_ in entries}
CONTINENT['js']='亚洲'
for k in CHINA:
    if k not in {'cn','js'}: REGIONS[k]='中国 · '+REGIONS[k]
UNRESOLVED.update({'other','aq','bv','hm','tf','um'})
NORTH={'us','ca'}
LEVELS={'P1':'同国','P2':'同洲跨国','P3':'跨洲','PU':'地区待核实',
        'matched':'校准版本已匹配','na':'不适用','pending':'校准版本待核实','multi':'多地区 · 未单独匹配'}

def version_for(code):
    if code not in REGIONS or code in REVIEW: return None
    return '北美' if code in NORTH else '非北美'

def validate(d):
    for k in ('careRegion','homeRegion'):
        if k in d and d[k] not in REGIONS: raise ValueError

def describe(d,out,checked):
    care=d.get('careRegion')
    home=d.get('homeRegion')
    items={}
    active=set(out['results'])|{x['id'] for x in out['combined']}
    def mark(k,p,reason,plain):
        items[k]=dict(level=p,label=LEVELS[p],reason=reason,patient=plain)
    def regional(k,source,target):
        if k not in active:return
        if not home or home in UNRESOLVED:
            mark(k,'PU',source+'。长期生活地区不明，无法对照。','长期生活地区未确定，研究背景仍需核对。')
            return
        if home==target or (target in CHINA and home in CHINA):
            grade='P1'
            relation='同国 · 未细分大区'
            if target=='cn_e':
                if home in {'cn_e','js'}: relation='同区 · 华东'
                elif home=='cn': relation='同国 · 大区未知'
                else: relation='跨区 · 中国境内'
        elif CONTINENT[home]==CONTINENT[target]:
            grade='P2'
            relation='跨国 · 同洲'
        else:
            grade='P3'
            relation='跨洲 · '+CONTINENT[target]+'与'+CONTINENT[home]
        mark(k,grade,source+'。按长期生活地区对照，'+relation+'。不能据此判断检验质量或个人预测准确性。',
             '这里只比较生活地区与研究地区，实际适用性仍需医生判断。')
        items[k]['label']=relation
    regional('I','IFX 研究来自中国华东地区江苏三家医院','cn_e')
    regional('V01','Framingham 研究来自美国','us')
    for k in ['G02','D02','D03']:
        regional(k,'采用中国成人指南','cn')
    if 'L04' in active:
        mark('L04','multi','aMAP 在多地区、不同族裔队列中验证，未指定单一参照地区，公式不含族裔项。','这项研究覆盖多个地区，不能由个人族裔判断预测是否准确。')
    if 'K04' in checked:
        if 'K' in active and out['results']['K'][0]>=60:
            mark('K04','na','eGFRcr 未落入 G3–G5。','本次肾功能估算超出该研究范围。')
        elif not version_for(care):
            mark('K04','pending','目前无法自动匹配该诊疗地区的校准版本。','需先核实长期肾病管理地区。')
        elif 'K04' in active:
            version=version_for(care)
            mark('K04','matched',f'已按长期肾病管理地区选择{version}版。地区分组较宽，未验证本院校准。','已结合主要诊疗地区选择公式，仍需医生核对。')
    return dict(care=REGIONS.get(care,'未知'),home=REGIONS.get(home,'未知'),items=items)
