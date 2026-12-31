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
 out=Path(__file__).resolve().parents[1]/'samples'
 t.wait_for_selector('#home:visible')
 t.screenshot(path=str(out/'home.png'))
 t.click('#openCheck')
 t.wait_for_selector('#checkAgain:enabled')
 print(t.inner_text('#checkList'),errors)
 assert t.inner_text('#checkList').count('通过')==5 and '未通过' not in t.inner_text('#checkList')
 t.click('#closeCheck')
 t.click('#density');t.click('#theme')
 t.reload();t.wait_for_selector('#home:visible')
 assert t.locator('body.dark.dense').count()
 t.screenshot(path=str(out/'night.png'))
 t.click('[data-page=entry]');t.click('#demo')
 t.click('[data-page=home]');t.click('#openCheck');t.wait_for_selector('#checkAgain:enabled')
 t.click('#closeCheck');t.click('[data-page=entry]')
 assert t.input_value('#HB0')=='115'
 t.check('#confirm');t.click('#run');t.click('#go')
 assert t.locator('#report select option').count()>2
 t.select_option('#report .tool select','1')
 assert t.evaluate('scrollY>0')
 t.click('#toTop');t.click('#pt')
 assert t.locator('#pt[aria-pressed=true]').count()
 for page in ['home','report','analysis','entry','batch','history','sources','scan','research']:
    t.set_viewport_size({'width':390,'height':844})
    t.click('[data-page='+page+']')
    assert t.evaluate('document.documentElement.scrollWidth<=390'),page
 assert not errors,errors
 b.close()
srv.shutdown()
