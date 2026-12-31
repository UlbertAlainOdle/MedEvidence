"""Local synthetic CSV round trip, including re-reading an original page."""
import sys,threading,csv,io,logging
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from app import app
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

samples=root/'samples'/'scan-suite'
logging.getLogger('werkzeug').setLevel(logging.ERROR)
server=make_server('127.0.0.1',0,app)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    t=browser.new_page(viewport={'width':1440,'height':1000})
    t.set_default_timeout(10000)
    errors=[]
    t.on('pageerror',lambda e:errors.append(str(e)))
    t.route('**/*',lambda r:r.continue_() if r.request.url.startswith(url+'/') else r.abort())
    t.goto(url+'/?view=entry');t.click('#routine');t.click('#scanOpen')
    def read(name,page=1):
        t.set_input_files('#scanFile',str(samples/name))
        t.fill('#scanPage',str(page));t.click('#readPage')
        t.wait_for_selector('#reviewPanel:visible')
    def download(which):
        t.once('dialog',lambda d:d.accept())
        with t.expect_download() as event:t.click(which)
        return event.value.path().read_bytes()
    def upload(rows,expected):
        buf=io.StringIO()
        csv.writer(buf).writerows(rows)
        with t.expect_response(url+'/scan-review'):
            t.set_input_files('#scanCsvFile',dict(name='test.csv',mimeType='text/csv',buffer=buf.getvalue().encode('utf-8-sig')))
        t.wait_for_function("text=>document.getElementById('scanCsvStatus').textContent.includes(text)",arg=expected)
    def draft():
        return list(csv.reader(io.StringIO(download('#scanDraft').decode('utf-8-sig'))))
    read('06-photo.png')
    assert t.evaluate('scanCsvSlope!==0 && staged.length===16')
    t.locator('#candidates .line').first.locator('button').first.click()
    assert t.locator('.scanCrop canvas').count()==2
    assert t.locator('#locator').evaluate("e=>getComputedStyle(e).transform!=='none'")
    t.locator('#scanCsvPanel').evaluate('e=>e.scrollIntoView()')
    if '--samples' in sys.argv:t.screenshot(path=str(samples/'csv-workflow.png'))
    t.set_viewport_size({'width':390,'height':844})
    assert t.evaluate('document.documentElement.scrollWidth<=390')
    t.set_viewport_size({'width':1440,'height':1000})
    read('05-limits.png')
    edge=draft()
    assert len(edge)==7 and any('<0.5' in r for r in edge)
    for row in edge[1:]:
        row[6]='已核对'
    upload(edge,'限定符')
    read('08-pages.pdf')
    other=draft()
    read('08-pages.pdf',2)
    upload(other,'行数不同')
    assert not t.evaluate('staged.some(r=>r.check.checked)') and t.is_disabled('#applyScan')
    read('04-ifx.png')
    rows=draft()
    assert len(rows)==14 and all(row[6]=='待核对' for row in rows[1:])
    if '--samples' in sys.argv:(samples/'04-review.csv').write_bytes(download('#scanDraft'))
    upload(rows,'没有标记')
    by={r[0]:r for r in rows[1:]}
    assert by['IBIL'][2]=='10.6' and by['IBIL'][7]
    by['Hb'][6]='已核对';by['SCr'][6]='仅数值';by['IBIL'][6]='已核对'
    by['IBIL'][3:6]=['µmol/L','2','14']
    by['ALB'][6]='跳过'
    by['Hb'][2]='=100+8'
    upload(rows,'明确数值')
    assert not t.evaluate("staged.some(r=>r.check.checked)")
    by['Hb'][2:6]=['10.8','g/dL','11.5','15']
    by['Hb'][8]='2'
    upload(rows,'原文件和页码')
    by['Hb'][8]='1'
    by['Hb'][10]='ME-other'
    upload(rows,'原文件和页码')
    by['Hb'][10]=by['SCr'][10]
    read('04-ifx.png')
    t.once('dialog',lambda d:d.accept())
    upload([rows[0],*reversed(rows[1:])],'已载入 3 项')
    assert t.is_disabled('#applyScan') and t.is_disabled('#scanWide')
    t.check('#sameCase')
    wide=download('#scanWide')
    assert 'lo:Cr0' not in wide.decode('utf-8-sig')
    t.click('#applyScan')
    assert t.input_value('#HB0')=='10.8' and t.input_value('#unitHB0')=='g/dL'
    assert t.input_value('#loHB0')=='11.5' and t.input_value('#IBIL0')=='10.6'
    assert t.input_value('#Cr0')=='76' and not t.input_value('#loCr0')
    assert not t.input_value('#ALB0') and not t.is_checked('#confirm')
    t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
    assert t.evaluate("snapshot.scanImports.HB0.via==='csv' && result.converted.HB0===108")
    t.click('[data-page=batch]')
    t.set_input_files('#batchFile',dict(name='wide.csv',mimeType='text/csv',buffer=wide))
    t.click('#batchParse');t.wait_for_selector('#batchReviewCard:visible')
    assert t.evaluate("batchRows.length===1 && batchRows[0].payload.units.HB0==='g/dL' && batchRows[0].payload.ranges.HB0[0]===11.5")
    assert not errors,errors
    browser.close()
server.shutdown()
print('CSV review and batch round trip passed')

