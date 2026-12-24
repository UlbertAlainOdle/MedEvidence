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
 t.goto(f'http://127.0.0.1:{srv.server_port}')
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
    t.check('#sameCase')
    if ext=='png':
        t.screenshot(path=str(Path(tempfile.gettempdir())/'checkscan.png'))
 t.click('#applyScan')
 assert t.input_value('#HB0')=='115' and t.input_value('#unitCr0')=='mg/dL'
 assert not t.input_value('#CRP0') and not t.is_checked('#confirm')
 assert not t.get_attribute('#original','src')
 t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 assert '75.14' in t.inner_text('#analysis')
 assert not errors,errors
 b.close()
srv.shutdown()
print('OCR checks passed')
