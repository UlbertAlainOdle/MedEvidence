"""Real browser encryption and comparisons. Synthetic inputs, isolated storage."""
import logging, sys, threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from research import five_cases as cases
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
from app import app

logging.getLogger('werkzeug').setLevel(logging.ERROR)
srv=make_server('127.0.0.1',0,app)
cases.url=f'http://127.0.0.1:{srv.server_port}'
threading.Thread(target=srv.serve_forever,daemon=True).start()
password='Synthetic follow-up only'
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    t=browser.new_page()
    t.set_default_timeout(6000)
    errors=[]
    t.on('pageerror',lambda error:errors.append(str(error)))

    def visit(data,save=False,legacy=False):
        out,doc,pt=cases.submit(t,'',data)
        assert 'MedEvidence 1.0.0' in doc and 'MedEvidence 1.0.0' in pt
        if out['problems']:
            assert '核对原单' in pt and '总胆固醇' in doc
        t.click('nav [data-page=history]')
        if save:
            t.click('#historySaveSingle')
            if legacy:
                # Simulate the old payload before using the real encryption path.
                t.evaluate("archivePending.version='0.20.0';archivePending.result.review_fields=[]")
            t.fill('#historyPassword',password)
            t.check('#historyConsent')
            t.click('#historyCommit')
            t.get_by_text('已加密保存；口令已清除。',exact=True).wait_for()
        return out

    def compare(index,month):
        row=t.locator('#historyList .historyRow').nth(index)
        row.locator('input').fill(password)
        row.get_by_role('button',name='解密查看').click()
        t.wait_for_selector('#trendPanel:visible')
        t.fill('#priorDate',f'2025-0{month}-01')
        t.fill('#currentDate','2025-05-01')
        t.check('#samePerson')
        t.click('#compareVisits')
        return {cells[0]:cells[-1] for cells in t.locator('#visitTable tbody tr').evaluate_all(
            "rows=>rows.map(r=>Array.from(r.cells,c=>c.textContent))")}

    ok=dict(tc=4,hdl=1,ldl=2,HB0=12,unitHB0='g/dL')
    bad=dict(tc=2,hdl=3,ldl=4,HB0=121)
    visit(ok,True)
    expected=visit(bad,True,legacy=True)
    visit(dict(tc=2,hdl=1,ldl=3,HB0=122),True)
    visit(dict(tc=5,hdl=1.2,ldl=2.4,HB0=130))
    stored=t.evaluate('JSON.stringify(localStorage)')
    assert compare(1,2)=={'Hb':'+9'}
    assert t.evaluate("archiveOpen.result.review_fields.length===0")
    assert 'HDL-C' in t.inner_text('#trendStatus') and 'LDL-C' in t.inner_text('#trendStatus')
    assert compare(0,3)=={'Hb':'+8','HDL-C':'+0.2'}
    assert t.evaluate("archiveOpen.version==='1.0.0' && archiveOpen.result.review_fields.join(',')==='ldl,tc'")
    assert compare(2,1)=={'TC':'+1','HDL-C':'+0.2','LDL-C':'+0.4','Hb':'+10'}
    for key,n in [('tc',2),('ldl',2),('hdl',3),('HB0',4)]:
        t.select_option('#trendPlot select',key)
        assert t.locator('#trendPlot circle').count()==n,key
    assert t.evaluate('JSON.stringify(localStorage)')==stored
    visit(dict(tc=2,hdl=3,ldl=1,HB0=125))
    assert compare(2,1)=={'Hb':'+5','LDL-C':'-1'}
    assert '2025-05-01' in t.inner_text('#trendStatus')
    visit(dict(tc=2,hdl=3,ldl=3))
    assert not compare(2,1)
    assert '没有可比' in t.inner_text('#trendStatus') and 'TC' in t.inner_text('#trendStatus')
    assert not t.locator('#trendPlot circle').count()
    visit(dict(tc=5,hdl=1,ldl=3))
    assert compare(2,1)=={'TC':'+1','HDL-C':'0','LDL-C':'+1'}
    t.evaluate("archiveOpen.synthetic=!example")
    t.click('#compareVisits')
    assert '不能混合' in t.inner_text('#trendStatus') and not t.locator('#trendPlot circle').count()
    t.evaluate("archiveOpen.synthetic=example;archiveOpen.snapshot.data.sex='F';snapshot.data.sex='M'")
    t.click('#compareVisits')
    assert '性别字段不同' in t.inner_text('#trendStatus') and not t.text_content('#visitTable')
    t.evaluate("archiveOpen.snapshot.data.sex='M';archiveOpen.snapshot.data.age=45;snapshot.data.age=43")
    t.click('#compareVisits')
    assert '当前年龄小于' in t.inner_text('#trendStatus')
    t.click('#historyLock')
    assert t.evaluate("!archiveOpen && !visits.size && !$('historyDetail').textContent")
    assert not t.text_content('#trendStatus') and not t.text_content('#visitTable')
    # Import exactly the same conflicting values using the batch CSV path.
    t.click('nav [data-page=batch]')
    raw=b'tc[mmol/L],hdl[mmol/L],ldl[mmol/L],HB0[g/L],modules\n2,3,4,121,R\n'
    t.set_input_files('#batchFile',{'name':'lipids.csv','mimeType':'text/csv','buffer':raw})
    t.click('#batchParse')
    t.wait_for_selector('#batchPreview table',state='attached')
    t.check('#batchConfirmed')
    t.click('#batchRun')
    t.wait_for_selector('#batchResults tbody tr')
    assert t.evaluate('batchOutput[0].result')==expected
    assert '总胆固醇' in t.inner_text('#batchResults')
    assert not errors,errors
    browser.close()
srv.shutdown()
print('Follow-up passed: encrypted legacy and new archives, current conflicts, mixed units, four dates, correction, lock')

