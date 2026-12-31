"""Deterministic, fictional lab reports. Run with --build to regenerate images."""
import sys, json, html, csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app import fields,labs,ALTERNATE
from local_scan import recognize,ALIASES

out=ROOT/'samples'/'scan-suite'
out.mkdir(exist_ok=True)
def panel(text):
    rows=[]
    for line in text.strip().splitlines():
        key,value,lo,hi=line.split()
        f=fields[key]
        rows.append(dict(key=key,abbr=f.get('abbr') or ALIASES[key],name=f['label'],value=value,unit=f['unit_or_codes'],interval=[lo,hi]))
    return rows

cbc=panel("""
wbc 6.82 3.5 9.5
neu 4.25 1.8 6.3
Lyn0 1.90 1.1 3.2
M0 0.45 0.1 0.6
eos 0.18 0.02 0.52
bas 0.04 0 0.06
neup 62.3 40 75
lymp 27.9 20 50
monp 6.6 3 10
eosp 2.6 0.4 8
basp 0.6 0 1
rbc 4.12 3.8 5.1
HB0 108 115 150
hct 33.0 35 45
mcv 80.1 82 100
mch 26.2 27 34
mchc 327 316 354
rdw 15.6 11 15
PLT0 315 125 350
mpv 9.4 7 13
""")
chem=panel("""
ALB0 38.5 40 55
tp 68.7 65 85
glob 30.2 20 40
ast 21 13 35
alt 19 7 40
GGT0 25 7 45
tbil 14.8 3 21
DBIL0 4.2 0 7
IBIL0 10.6 2 14
Cr0 76 44 97
UA0 288 155 357
urea 5.63 2.6 7.5
Ca0 2.31 2.11 2.52
na 138 137 147
pot 4.18 3.5 5.3
cl 102 99 110
""")
ifx=[next(x for x in cbc+chem+panel('ESR0 28 0 20\nCRP0 8.25 0 5') if x['key']==k) for k in 'M0 Lyn0 PLT0 HB0 ESR0 CRP0 GGT0 IBIL0 DBIL0 ALB0 Ca0 Cr0 UA0'.split()]
edge=panel('CRP0 <0.5 0 5\nalt >400 7 40\nHB0 118 115 150\nHB0 123 115 150\nCr0 86 44 97\nALB0 41.2 40 55')
cases={'01-cbc':('血常规 · 五分类',cbc),'02-chem':('生化检验',chem),'03-dual':('生化检验 · 双栏',chem),'04-ifx':('IFX 治疗前检验汇总',ifx),'05-limits':('限定符与重复项',edge),'06-photo':('拍照模拟',chem),'07-blur':('模糊模拟',chem)}
cases['09-missing']=('补录练习',[chem[0],dict(chem[14],abbr='K+',name='血清钾测定'),chem[9]])
style="""<meta charset="utf-8"><style>
@page{size:1160px 1510px;margin:0}*{box-sizing:border-box}body{margin:0;color:#162b39;background:white;font:21px Arial,'Microsoft YaHei'}
article{padding:42px 48px;break-after:page}article:last-child{break-after:auto}
header,footer,section{display:flex;justify-content:space-between;align-items:center}
header{font-size:22px;letter-spacing:2px;color:#145f69}b{font-size:18px}
h1{text-align:center;font-size:32px;letter-spacing:4px;margin:25px 0}
section,footer{font-size:18px;border-top:2px solid #225767;padding:16px 0}
main{display:flex;gap:38px}table{width:100%;border-collapse:collapse;table-layout:fixed}
th,td{text-align:left;padding:12px 6px;white-space:nowrap;border-bottom:1px solid #d7dee3}
th{background:#e8f0f3}td:nth-child(2){font-size:18px}footer{margin-top:18px;color:#52636c}
em{color:#963707;font-style:normal}small{font-size:17px;color:#52636c}
</style>"""
def report(code,title,rows,page='1 / 1'):
    dual=code=='03-dual'
    def table(part):
        heads=['项目','名称','结果','提示','单位','参考区间']
        sizes=[15,30,13,9,15,18] if not dual else [14,27,13,9,17,20]
        body=''
        for r in part:
            v=r['value'];a,b=r['interval']
            flag='' if v[0] in '<>' else '↑' if float(v)>float(b) else '↓' if float(v)<float(a) else ''
            cells=[r['abbr'],r['name'],html.escape(v),'<em>'+flag+'</em>',r['unit'],a+' - '+b]
            body+='<tr>'+''.join('<td>'+c+'</td>' for c in cells)+'</tr>'
        return '<table><tr>'+''.join(f'<th style="width:{n}%">{h}</th>' for h,n in zip(heads,sizes))+'</tr>'+body+'</table>'
    tables=table(rows[:8])+table(rows[8:]) if dual else table(rows)
    return f"""<article><header>模拟医学检验中心 <b>合成样本　/　禁止临床使用</b></header>
    <h1>{title}报告单</h1><section>样本编号　DEMO-{code[:2]}<span>采样　2025-06-18　08:30</span>检验科　科研演示</section>
    <main>{tables}</main><footer>仅用于软件测试，参考区间为示意值 <span>第 {page} 页</span></footer></article>"""

def build():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome',headless=True)
        t=b.new_page()
        for code,(title,rows) in cases.items():
            t.set_viewport_size(dict(width=1880 if code=='03-dual' else 1160,height=1600))
            css={'06-photo':'body{background:#ddd;padding:35px}article{background:linear-gradient(107deg,#d7d7cf,white 40%);transform:perspective(8000px) rotateY(6deg) rotate(-1deg);box-shadow:0 5px 15px #5556;padding:30px}','07-blur':'article{filter:blur(5px)}'}.get(code,'')
            t.set_content(style+'<style>'+css+'</style>'+report(code,title,rows))
            t.screenshot(path=str(out/(code+'.png')),clip=dict(x=0,y=0,width=t.viewport_size['width'],height=t.evaluate("document.querySelector('article').offsetHeight")+ (76 if css else 0)))
        t.set_content(style+report('08','血常规',cbc,'1 / 2')+report('08','生化检验',chem,'2 / 2'))
        t.pdf(path=str(out/'08-pages.pdf'),prefer_css_page_size=True,print_background=True)
        b.close()

if __name__=='__main__':
    if '--build' in sys.argv:build()
    tests=[(k+'.png',1,v[1]) for k,v in cases.items()]+[('08-pages.pdf',1,cbc),('08-pages.pdf',2,chem)]
    answers=[];results=[]
    for name,page,truth in tests:
        data=recognize((out/name).read_bytes(),page,fields,labs,ALTERNATE)
        correct=units=intervals=wrong=matched=blocked=0
        for r in truth:
            answers.append(dict(file=name,page=page,**r))
            found=[x for x in data['rows'] if x['key']==r['key']]
            if not found:continue
            matched+=1
            if all(x['warnings'] for x in found):blocked+=1;continue
            if len(found)!=1 or r['value'][0] in '<>' or name.startswith('07') or sum(x['key']==r['key'] for x in truth)>1:
                wrong+=1;continue
            row=found[0]
            val=float(row['value'])==float(r['value'])
            unit=row['unit']==r['unit']
            ref=row['interval'] and list(map(float,row['interval']))==list(map(float,r['interval']))
            correct+=int(val);units+=int(unit);intervals+=int(bool(ref))
            wrong+=int(not val or not unit or bool(row['interval'] and not ref))
        wrong+=sum(not x['warnings'] and x['key'] not in {r['key'] for r in truth} for x in data['rows'])
        stats=[name,page,len(truth),matched,blocked,correct,units,intervals,wrong,data['issue']]
        print(*stats,flush=True);results.append(stats)
    (out/'answers.json').write_text(json.dumps(answers,ensure_ascii=False,indent=2),encoding='utf8')
    with (out/'results.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['文件','页','原单行数','匹配项目行','被拦截','可选值正确','可选单位正确','区间正确','误放行或错区间','页面提示']);w.writerows(results)
    if any(x[-2] for x in results):raise SystemExit('Check mismatches')

