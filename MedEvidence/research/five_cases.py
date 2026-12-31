"""Five synthetic workflow tests. No observed outcomes or clinical performance estimates."""
import sys, threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import app
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

# Freeze expected values before submitting any form. Cases 3 and 5 include a corrupted copy.
anemia=dict(age=37,sex='F',altitude=55,hb='yes',unitHB0='g/dL',HB0=9.6,loHB0=12,
            rbc=4,hct=30,mcv=75,mch=24,mchc=320,rdw=17.2,hirdw=14.5,PLT0=419,
            CRP0=26,hiCRP0=5,ferr=65,fe=6,tibc=50,tsat=12,wbc=8.5,neu=5.1,neup=60)
renal=dict(age=60,sex='M',renal='yes',unitCr0='mg/dL',Cr0=1.5,hiCr0=1.2,cys=1.8,
           na=138,cl=103,co2=21,glu=7.2,a1c=6.2,tc=6.1,hdl=1.1,tg=2.5,ldl=3.8)
liver=dict(age=61,sex='M',unitALB0='g/dL',ALB0=3.5,PLT0=110,loPLT0=125,ast=66,
           hiast=40,alt=57,tbil=26,DBIL0=8,IBIL0=18,tp=72,glob=37)
failures=[]
def expect(name,check):
    if not check: failures.append(name)
    print(name,'PASS' if check else 'FAIL')

def submit(page,mod,data,gates=()):
    page.goto(url+'/?view=entry')
    page.wait_for_selector('#gateK04',state='attached')
    page.click('#routine');page.check('#showrange')
    for m in mod: page.check('#options input[value="'+m+'"]')
    page.evaluate("""values=>{
      for(const [key,val] of Object.entries(values)){
        const el=document.getElementById(key)
        el.value=String(val)
        el.dispatchEvent(new Event('input',{bubbles:true}))
      }
    }""",data)
    for k in gates: page.check('#gate'+k)
    def run(button):
        with page.expect_response(url+'/evaluate') as response: page.click(button)
        out=response.value.json()
        page.wait_for_selector('#go')
        return out
    page.check('#confirm')
    out=run('#run')
    if out.get('clips') and 'I' in out['blocked']:
        page.click('#back')
        out=run('#verified')
    page.click('#go')
    doc='\n'.join(page.locator('#report > :not(.tool)').all_inner_texts())
    page.click('#pt')
    return out,doc,'\n'.join(page.locator('#report > :not(.tool)').all_inner_texts())

def cases(page):
    # No observed IFX outcomes. Check invariants and safe suppression only.
    cd1=dict(age=32,sex='F',altitude=90,hb='yes',ifx='yes',Perianal='1',M0=.53,
             Lyn0=1.72,PLT0=326,HB0=104,ESR0=38,CRP0=18,GGT0=23,IBIL0=5,
             DBIL0=2.5,ALB0=36,Ca0=2.21,Cr0=65,UA0=248,wbc=7.1,mcv=76)
    out,doc,pt=submit(page,'IH',cd1)
    alt=dict(cd1,HB0=10.4,unitHB0='g/dL',ALB0=3.6,unitALB0='g/dL',CRP0=1.8,unitCRP0='mg/dL')
    converted,_,_=submit(page,'IH',alt)
    expect('1 IFX equivalent units and dual reports','I' in out['results'] and
           out['results']==converted['results'] and '中度贫血' in doc and '小细胞性' in doc and
           'TreeSHAP' in doc and 'TreeSHAP' not in pt and '黏膜愈合' in pt)
    cd2=dict(age=44,sex='M',renal='yes',ifx='yes',Perianal='0',M0=.71,Lyn0=1.3,
             PLT0=378,HB0=119,ESR0=28,CRP0=13,GGT0=29,IBIL0=6,DBIL0=3,tbil=9,
             ALB0=39,Ca0=2.25,Cr0=81,UA0=332,tp=71,glob=32)
    ok,_,_=submit(page,'IK',cd2)
    expect('2 clean baseline','I' in ok['results'] and not ok['problems'])
    for key,change in [('bilirubin',dict(tbil=14)),('protein',dict(glob=18)),('WBC',dict(wbc=1.1))]:
        bad,doc,pt=submit(page,'IK',dict(cd2,**change))
        expect('2 block IFX on '+key, 'I' in bad['blocked'] and 'I' not in bad['results'] and
               bool(bad['problems']) and bad['results']['K']==ok['results']['K'] and
               'TreeSHAP' not in doc and 'IFX · 52 周黏膜愈合概率' not in pt)
    out,doc,pt=submit(page,'H',anemia,['I03'])
    expect('3 anemia',all(t in doc for t in ['中度贫血','小细胞性','12.0%','缺铁与慢性病贫血并存','96 g/L'])
           and '同时缺铁' in pt and not out['problems'])
    bad,doc,pt=submit(page,'H',dict(anemia,fe=18),['I03'])
    expect('3 reject contradictory TSAT','TSAT' in doc and '36.000%' in doc and '中度贫血' in doc and
           '同时缺铁' not in pt and '暂不判断是否缺铁' in pt and
           {i['id'] for i in bad['combined']}=={'H02'} and 'I03' in bad['pending'])
    out,doc,pt=submit(page,'K',renal,['K02','E01','G01'])
    expect('4 numeric and flags',all(t in doc for t in ['53.0','G3a','43.0','G3b','14 mmol/L','两项分层不一致','5.0 mmol/L']) and '两项分层不一致' in pt)
    expect('4 overview shows both estimates',all(t in doc.split('常规检验')[0] for t in ['G3a','G3b','53.0','43.0','分级不一致','GLU 与 HbA1c']) and
           all(t in pt.split('常规检验')[0] for t in ['53.0','43.0','分级不同','空腹血糖']))
    for key,inp in [('original',liver),('corrupt',dict(liver,DBIL0=28))]:
        out,doc,pt=submit(page,'',inp,['L04','L05','P01','P02'])
        if key=='original':
            expect('5 liver',all(t in doc for t in ['66.83','高风险组','1.50','超过肝硬化切点','37.0 g/L','0.95']) and '高风险组' in pt and '66.83' not in pt)
        else:
            expect('5 reject bilirubin',bool(out['problems']) and 'L04' in out['pending'] and '66.83' not in doc and '高风险组' not in pt and '1.50' in doc)
if __name__=='__main__':
    server=make_server('127.0.0.1',0,app.app)
    url=f'http://127.0.0.1:{server.server_port}'
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(channel='chrome',headless=True)
            page=b.new_page()
            page.set_default_timeout(4000)
            page.route('**/*',lambda route:route.continue_() if route.request.url.startswith(url+'/') else route.abort())
            cases(page)
            b.close()
    finally:
        server.shutdown()
    if failures: raise SystemExit('Unresolved: '+', '.join(failures))
