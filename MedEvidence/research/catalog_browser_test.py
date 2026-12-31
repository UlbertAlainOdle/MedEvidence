import sys,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import app
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
srv=make_server('127.0.0.1',0,app)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 t=b.new_page(viewport={'width':1360,'height':940})
 t.set_default_timeout(5000)
 errors=[]
 t.on('pageerror',lambda e:errors.append(str(e)))
 t.goto(f'http://127.0.0.1:{srv.server_port}')
 t.click('#openGuide')
 assert t.locator('.guideItem').count()==42
 t.fill('#searchGuide','SCr')
 assert t.locator('.guideItem:visible').count()>=4
 t.locator('.guideItem:visible summary').first.click()
 assert 'µmol/L' in t.inner_text('#guideList')
 t.click('nav [data-page=sources]')
 assert t.locator('#refs .insight a:first-of-type').count()==42
 assert t.is_hidden('#otherRules h3:first-of-type')
 assert t.locator('#coverageIndex tbody tr').count()==71
 if '--samples' in sys.argv:
    import tempfile,json
    urls=t.locator('#refs a').evaluate_all("a=>[...new Set(a.map(e=>e.getAttribute('href')))]")
    Path(tempfile.gettempdir(),'med-refs.json').write_text(json.dumps(urls))
    print('Unique sources',len(urls))
 assert t.evaluate("Array.from(document.querySelectorAll('#refs a')).every(a=>a.target==='_blank'&&(a.protocol==='https:'||a.pathname==='/ifx-paper'))")
 article='https://www.wjgnet.com/1007-9327/full/v33/i6/124353.htm'
 paper=t.locator('#refs .insight').filter(has_text='Pretreatment prediction of mucosal healing')
 assert paper.count()==1 and '2027;33(6):124353' in paper.inner_text()
 assert paper.locator('a').evaluate_all("a=>a.map(e=>e.getAttribute('href'))")==[article,'https://doi.org/10.3748/wjg.124353','/ifx-paper']
 assert t.request.get(f'http://127.0.0.1:{srv.server_port}/ifx-paper').body().startswith(b'%PDF')
 assert t.evaluate("Array.from([0,1,2]).every(i=>new Set(Array.from(document.querySelectorAll('.coverageTable tr'),r=>r.cells[i].getBoundingClientRect().left)).size===1)")
 t.locator('#coverageIndex summary').first.click()
 def shot(name):
    if '--samples' in sys.argv:t.screenshot(path=str(Path(__file__).resolve().parents[1]/'samples'/name))
 t.locator('#coverageIndex').evaluate("el=>el.scrollIntoView()")
 shot('coverage.png')
 t.set_viewport_size({'width':390,'height':844})
 assert t.evaluate('document.documentElement.scrollWidth<=390')
 t.set_viewport_size({'width':1360,'height':940})
 t.click('nav [data-page=batch]')
 def upload(csv):
    t.locator('#batchFile').set_input_files({'name':'synthetic.csv','mimeType':'text/csv','buffer':csv.encode()})
    t.click('#batchParse')
    t.wait_for_selector('#batchPreview table',state='attached')
 upload('HB0[g/L],tc[mmol/L],hdl[mmol/L]\n110,5.2,\n120,,1.1\n')
 assert t.evaluate("all('#batchDefaultModules input').map(x=>x.value)")==['H']
 assert not t.locator('#batchJointPlan input,#batchRegionalPlan select,#batchExcludePlan input').count()
 assert not t.locator('#batchCommonContext [data-context-key=waist]').count()
 t.locator('#batchReviewCard').evaluate("el=>el.scrollIntoView()")
 shot('batch-filter.png')
 upload('Cr0[µmol/L],tc[mmol/L],hdl[mmol/L]\n75,,\n,5.3,1.2\n')
 assert t.evaluate("all('#batchDefaultModules input').map(x=>x.value)")==['K']
 assert t.locator('#batchJointPlan input[value=V01]').count()==1
 assert not t.locator('#batchRowRules input[value=V01]').count()
 assert t.evaluate("effectiveBatchPayload(batchRows[1]).payload.modules")==['R']
 assert not errors,errors
 b.close()
srv.shutdown()
print('Input guide, sources, 71-row index and sparse batch filtering passed')
