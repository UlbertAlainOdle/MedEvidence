"""End-to-end workspace tests on synthetic cases only."""
import io,json,sys,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import app
from openpyxl import Workbook
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
srv=make_server('127.0.0.1',0,app)
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}'
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    t=browser.new_page(viewport={'width':1380,'height':910})
    t.set_default_timeout(8000)
    errors=[];t.on('pageerror',lambda e:errors.append(str(e)))
    t.goto(url);t.wait_for_selector('#home:visible')
    t.click('#home [data-open=batch] >> nth=0')
    t.locator('#batchFile').set_input_files({'name':'synthetic.csv','mimeType':'text/csv','buffer':b'age,sex,HB0[g/L],lo:HB0,modules\n42,F,115,120,R\n56,M,140,130,R\n55,M,x,120,R\n'})
    t.click('#batchParse');t.wait_for_selector('#batchPreview table',state='attached')
    assert t.locator('#batchPreview tbody tr').count()==3
    assert t.is_disabled('#batchRun')
    t.check('#batchConfirmed');t.click('#batchRun')
    t.wait_for_selector('#batchResults tbody tr')
    assert t.locator('#batchResults tbody tr').count()==3
    assert t.evaluate("batchOutput[0].result.notes[0][0]==='HB0' && batchOutput[2].error")
    assert t.evaluate("Object.keys(localStorage).filter(k=>k.startsWith(archivePrefix)).length===0")
    t.click('#batchSave');t.wait_for_selector('#history:visible')
    t.fill('#historyPassword','Synthetic archive passphrase 123')
    t.check('#historyConsent');t.click('#historyCommit')
    t.get_by_text("已加密保存；口令已清除。",exact=True).wait_for()
    assert t.evaluate("Object.keys(localStorage).filter(k=>k.startsWith(archivePrefix)).length===1")
    assert t.evaluate("Object.values(localStorage).every(s=>!s.includes('HB0')&&!s.includes('Synthetic archive passphrase'))")
    t.reload();t.wait_for_selector('#home:visible');t.click('nav [data-page=history]')
    assert t.locator('#historyList .historyRow').count()==1
    t.fill('#historyList .historyRow:first-child input','incorrect-password');t.click('#historyList .historyRow button:first-of-type')
    t.get_by_text("解密失败：口令不正确或记录已损坏。",exact=True).wait_for()
    t.fill('#historyList .historyRow:first-child input','Synthetic archive passphrase 123');t.click('#historyList .historyRow button:first-of-type')
    t.click('#historyRaw summary')
    t.wait_for_selector('#historyDetail:visible')
    assert 'HB0' in t.inner_text('#historyDetail')
    t.click('#historyLock');assert not t.is_visible('#historyDetail')
    t.click('nav [data-page=batch]')
    workbook=Workbook();workbook.active.append(['age','sex','HB0[g/L]','modules']);workbook.active.append([42,'F',120,'R']);out=io.BytesIO();workbook.save(out)
    t.locator('#batchFile').set_input_files({'name':'synthetic.xlsx','mimeType':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','buffer':out.getvalue()})
    t.click('#batchParse');t.wait_for_selector('#batchPreview tbody tr',state='attached')
    assert t.locator('#batchPreview tbody tr').count()==1
    t.check('#batchConfirmed');t.click('#batchRun');t.wait_for_selector('#batchResults tbody tr')
    assert t.evaluate('batchOutput[0].result!==undefined')
    t.click('nav [data-page=home]');t.click('#home [data-open=entry] >> nth=0')
    t.wait_for_selector('#entry:visible');t.click('#routine');t.fill('#HB0','123');t.check('#confirm');t.click('#run');t.wait_for_selector('#analysis:visible')
    t.click('#go');t.click('.reviewTools summary');t.fill('#reviewCode','TEST-01')
    assert t.is_disabled('#reviewSave')
    t.check('#reviewOK');t.click('#reviewSave')
    assert '科研复核已记录' in t.inner_text('#report')
    t.click('#pt');assert 'TEST-01' not in t.inner_text('#report')
    t.click('nav [data-page=history]');t.click('#historySaveSingle');t.fill('#historyPassword','Synthetic archive passphrase 123');t.check('#historyConsent');t.click('#historyCommit')
    t.get_by_text("已加密保存；口令已清除。",exact=True).wait_for()
    assert t.locator('#historyList .historyRow').count()==2
    with t.expect_download() as saved:t.click('#historyList .historyRow button:nth-of-type(2)')
    backup=saved.value.path()
    assert 'TEST-01' not in backup.read_text(encoding='utf8')
    t.once('dialog',lambda d:d.accept());t.click('#historyList .historyRow button:last-of-type')
    assert t.locator('#historyList .historyRow').count()==1
    t.click('#restorePanel summary')
    t.fill('#restorePassword','incorrect-password');t.set_input_files('#restoreFile',backup)
    t.get_by_text('未恢复。',exact=False).first.wait_for()
    assert t.locator('#historyList .historyRow').count()==1
    t.fill('#restorePassword','Synthetic archive passphrase 123');t.once('dialog',lambda d:d.accept());t.set_input_files('#restoreFile',backup)
    t.get_by_text('已恢复加密归档',exact=False).first.wait_for()
    assert t.locator('#historyList .historyRow').count()==2
    t.click('nav [data-page=entry]');t.fill('#HB0','132');t.check('#confirm');t.click('#run')
    t.wait_for_selector('#analysis:visible');t.click('nav [data-page=history]')
    t.fill('#historyList .historyRow:first-child input','Synthetic archive passphrase 123');t.click('#historyList .historyRow button:first-of-type')
    t.wait_for_selector('#trendPanel')
    assert t.evaluate("!snapshot.signoff && archiveOpen.snapshot.signoff.by==='TEST-01'")
    t.fill('#priorDate','2024-01-01');t.fill('#currentDate','2024-04-01')
    t.click('#compareVisits');assert not t.locator('#visitTable tr').count()
    t.check('#samePerson');t.click('#compareVisits');assert '+9' in t.inner_text('#visitTable')
    assert t.locator('#trendPlot circle').count()==2
    t.evaluate('''() => {
      const previous=structuredClone(archiveOpen)
      previous.date="synthetic-earlier"
      previous.snapshot.data.HB0=101
      archiveOpen=previous
      prepareTrend()
    }''')
    t.fill('#priorDate','2023-12-01');t.fill('#currentDate','2024-04-01')
    t.check('#samePerson');t.click('#compareVisits')
    assert t.locator('#trendPlot circle').count()==3 and '101' in t.inner_text('#trendPlot')
    t.click('#historyLock');assert not t.locator('#visitTable tr').count() and t.is_hidden('#trendPanel')
    assert t.evaluate('visits.size===0')
    # Regional batch uses the identical evaluate endpoint and explicit gates.
    t.click('nav [data-page=batch]')
    fixture=('age,sex,homeRegion,tc[mmol/L],hdl[mmol/L],ldl[mmol/L],tg[mmol/L],glu[mmol/L],sbp,dbp,waist,bpRx,smoke,dm,tgRx,hdlRx,lipidFasting,ldlMethod,regionalCvd,regionalMets,regionalLipids,modules\\n'
             '50,M,jp,5.5,1.3,3.2,1.8,5.8,140,85,85,no,yes,no,no,no,yes,direct,yes,yes,yes,R\\n')
    fixture=fixture.replace('\\n','\n')
    t.locator('#batchFile').set_input_files({'name':'synthetic-regional.csv','mimeType':'text/csv','buffer':fixture.encode()})
    t.click('#batchParse');t.wait_for_selector('#batchPreview tbody tr',state='attached');t.check('#batchConfirmed');t.click('#batchRun')
    t.wait_for_selector('#batchResults tbody tr')
    assert t.evaluate("batchOutput[0].result.regional.length===3 && batchOutput[0].result.regional.every(r=>r.status==='ok')")
    # Single-case selects a region and confirms after input edits.
    t.reload();t.wait_for_selector('#home:visible');t.click('#home [data-open=entry] >> nth=0')
    t.click('#routine')
    t.locator('#populationFields select').first.select_option(label='亚洲 · 东亚') if '亚洲 · 东亚' in t.locator('#homeRegionGroup').inner_text() else t.evaluate("(()=>{const group=document.getElementById('homeRegionGroup');const option=[...group.options].find(o=>o.value.includes('亚洲')&&!o.value.includes('中国'));if(option){group.value=option.value;group.dispatchEvent(new Event('input',{bubbles:true}))}})()")
    # Choose the actual group containing JP without relying on label naming.
    t.evaluate("""async()=>{const data=await fetch('/regions').then(r=>r.json());const g=data.groups.find(x=>x[1].some(r=>r[0]==='jp'))[0];const sel=document.getElementById('homeRegionGroup');sel.value=g;sel.dispatchEvent(new Event('input',{bubbles:true}));const c=document.getElementById('homeRegion');c.value='jp';c.dispatchEvent(new Event('input',{bubbles:true}))}""")
    t.click('#riskPanel summary')
    t.fill('#sbp','140');t.select_option('#smoke','no');t.select_option('#dm','no')
    t.click('#regionalPanel summary')
    t.check('#regionalCvd')
    t.fill('#age','50');t.select_option('#sex','M')
    t.evaluate("chooseGroup('全部')")
    t.fill('#tc','5.5');t.fill('#hdl','1.3')
    assert not t.is_checked('#regionalCvd')
    t.check('#regionalCvd');t.check('#confirm');t.click('#run')
    t.wait_for_selector('#analysis:visible')
    assert 'SCORE2' in t.inner_text('#analysis') and t.evaluate("result.regional[0].status==='ok'")
    t.click('nav [data-page=research]');assert t.is_visible('#research')
    t.click('nav [data-page=assistant]');assert t.is_visible('#assistant')
    t.set_viewport_size({'width':390,'height':844});t.click('nav [data-page=home]')
    assert t.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
    assert not errors,errors
    browser.close()
print('Workspace checks passed: home, CSV, XLSX, batch, history encryption, persistence, wrong password, lock, single save, navigation, mobile')
