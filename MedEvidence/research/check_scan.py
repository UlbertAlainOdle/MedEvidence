"""Synthetic OCR / gate tests. Run in MedEvidence."""
import sys,threading,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from app import app,fields,labs,ALTERNATE
from local_scan import parse,recognize
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
from PIL import Image, ImageFilter
from io import BytesIO

def token(x,y,s):
    return ([[x,y],[x+40,y],[x+40,y+16],[x,y+16]],s,.99)
header=[token(150,10,'结果'),token(290,10,'单位'),token(430,10,'参考区间')]
def row(y,value='112',unit='g/L',x=150):
    return [token(10,y,'Hb'),token(x,y,value),token(290,y,unit)]
for bad in [row(50,'<110'),row(50,unit='mg/L'), row(50,x=430),row(50)+row(100),row(50)+[token(200,50,'7')]]:
    assert all(not r['value'] and r['warnings'] for r in parse(header+bad,fields,labs,ALTERNATE,600))
for raw in ['0-0','30-20','1..2-3','1 0-20','15','-1-5']:
    assert parse(header+row(50)+[token(430,50,raw)],fields,labs,ALTERNATE,600)[0]['interval'] is None
panel=[token(10,10,'项目')]+header+row(50)+[token(430,50,'120 – 150')]
right=[([[x+550,y] for x,y in box],t,c) for box,t,c in panel]
assert parse(panel,fields,labs,ALTERNATE,600)[0]['interval']==['120','150']
assert all(not r['value'] for r in parse(panel+right,fields,labs,ALTERNATE,1200))
different=[(box,{'Hb':'SCr','g/L':'µmol/L'}.get(t,t),c) for box,t,c in right]
dual=parse(panel+different,fields,labs,ALTERNATE,1200)
assert [r['key'] for r in dual]==['HB0','Cr0'] and all(r['value']=='112' for r in dual)
buf=BytesIO()
Image.open(root/'samples/ocr.png').filter(ImageFilter.GaussianBlur(6)).save(buf,'PNG')
blur=recognize(buf.getvalue(),1,fields,labs,ALTERNATE)
assert blur['issue'] and not blur['rows']
client=app.test_client()
assert client.post('/scan',data=b'x',content_type='application/octet-stream').status_code==403
srv=make_server('127.0.0.1',0,app)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 t=b.new_page(viewport={'width':1440,'height':1000})
 t.set_default_timeout(15000)
 errors=[]
 t.on('pageerror',lambda e:errors.append(str(e)))
 t.goto(f'http://127.0.0.1:{srv.server_port}/?view=entry')
 t.click('#routine');t.click('#scanOpen')
 for ext in ['png','pdf']:
    t.set_input_files('#scanFile',str(root/('samples/ocr.'+ext)))
    t.click('#readPage')
    t.wait_for_selector('#candidates .line')
    assert not t.input_value('#HB0') and t.is_disabled('#applyScan')
    assert t.get_by_role('checkbox',name='确认 CRP').is_disabled()
    t.get_by_role('checkbox',name='确认 Hb',exact=True).check()
    assert t.is_disabled('#applyScan')
    t.get_by_role('checkbox',name='确认 SCr',exact=True).check()
    t.get_by_role('checkbox',name='核对区间 Hb',exact=True).check()
    t.check('#sameCase')
    if ext=='png':
        t.screenshot(path=str(Path(tempfile.gettempdir())/'checkscan.png'))
 t.click('#applyScan')
 assert t.input_value('#HB0')=='115' and t.input_value('#unitCr0')=='mg/dL'
 assert t.input_value('#loHB0')=='120' and t.input_value('#hiHB0')=='150' and not t.input_value('#loCr0')
 assert not t.input_value('#CRP0') and not t.is_checked('#confirm')
 assert not t.get_attribute('#original','src')
 t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 assert '75.14' in t.inner_text('#analysis')
 # Review workflow on a real rendered fixture with an intentionally unfamiliar K+ label.
 t.reload();t.click('#routine');t.click('#scanOpen')
 def read(name):
    t.set_input_files('#scanFile',str(root/'samples'/'scan-suite'/name))
    t.click('#readPage');t.wait_for_selector('#candidates .line')
 read('09-missing.png')
 assert not t.locator('#candidates [aria-label="确认 K"]').count()
 t.click('#scanAdd')
 editor=t.locator('#scanEditor')
 editor.get_by_label('检验项目').select_option('pot')
 editor.get_by_label('原单位').select_option('mmol/L')
 editor.get_by_label('原单数值').fill('4.18')
 editor.get_by_label('参考下限').fill('5.3')
 editor.get_by_label('参考上限').fill('3.5')
 editor.locator('.primary').click()
 assert '请核对区间' in editor.inner_text()
 editor.get_by_label('参考下限').fill('3.5')
 editor.get_by_label('参考上限').fill('5.3')
 editor.locator('.primary').click()
 t.click('[data-filter=pending]')
 t.get_by_label('确认 K',exact=True).check()
 t.get_by_label('核对区间 K',exact=True).check()
 t.click('[data-filter=all]')
 t.check('#sameCase')
 t.locator('#candidates .line').first.get_by_role('button',name='修正').click()
 assert t.is_disabled('#applyScan') and not t.is_checked('#sameCase')
 editor.get_by_label('原单数值').fill('38.5')
 editor.locator('.primary').click()
 assert not t.get_by_label('确认 ALB',exact=True).is_checked()
 t.get_by_label('确认 ALB',exact=True).check()
 t.click('[data-filter=done]')
 assert t.locator('#candidates .line:visible').count()==2
 t.click('[data-filter=all]')
 t.locator('#candidates .line').nth(1).get_by_text('忽略').click()
 t.check('#sameCase');t.click('#applyScan')
 assert t.input_value('#pot')=='4.18' and t.input_value('#lopot')=='3.5'
 assert not t.input_value('#Cr0') and not t.input_value('#loALB0')
 t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 assert t.evaluate("snapshot.scanImports.pot.method==='manual' && snapshot.scanImports.ALB0.original.value==='38.5'")
 t.reload();t.click('#routine');t.click('#scanOpen')
 read('05-limits.png')
 assert t.locator('#candidates .line[data-state=blocked]').count()==4
 assert t.locator('#candidates .line[data-state=blocked]').get_by_text('手动填写').count()==0
 read('03-dual.png')
 t.locator('#candidates .line').nth(9).locator('button').first.click()
 assert t.evaluate("parseFloat(locator.style.left)>40")
 t.set_viewport_size({'width':390,'height':844})
 assert t.evaluate('document.documentElement.scrollWidth<=390')
 t.set_viewport_size({'width':1440,'height':1000})
 read('04-ifx.png')
 t.click('[data-filter=blocked]')
 t.locator('#candidates .line:visible').first.get_by_text('手动填写').click()
 assert editor.get_by_label('检验项目').input_value()=='IBIL0'
 editor.get_by_label('原单位').select_option('µmol/L')
 editor.get_by_label('原单数值').fill('10.6')
 editor.locator('.primary').click()
 assert not t.get_by_label('确认 IBIL',exact=True).is_checked()
 t.locator('#candidates .line').first.locator('button').first.click()
 t.wait_for_selector('.scanCrop canvas')
 t.locator('#reviewPanel').evaluate("e=>e.scrollIntoView()")
 t.screenshot(path=str(root/'samples'/'scan-review-v2.png'))
 assert not errors,errors
 b.close()
srv.shutdown()
print('OCR checks passed')
