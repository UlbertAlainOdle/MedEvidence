import io,sys,threading
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import app
from openpyxl import Workbook
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright

def main():
    s=make_server('127.0.0.1',0,app);threading.Thread(target=s.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome',headless=True)
        t=b.new_page(viewport={'width':1380,'height':910});t.set_default_timeout(10000)
        errors=[];t.on('pageerror',lambda e:errors.append(str(e)))
        t.goto(f'http://127.0.0.1:{s.server_port}');t.wait_for_selector('#home:visible')
        t.click('nav [data-page=batch]')
        t.locator('#batchFile').set_input_files({'name':'synthetic.csv','mimeType':'text/csv','buffer':b'Age,Hb,ABC,Unknown\n42,115,2.1,discard\n41,120,bad,discard\n56,130,1.8,discard\n'})
        t.click('#batchParse');t.wait_for_selector('#batchMapping table')
        assert t.get_by_label('第 1 列对应字段').input_value()=='age'
        assert t.get_by_label('第 2 列对应字段').input_value()=='HB0'
        assert t.get_by_label('第 2 列单位').input_value()==''
        assert t.is_disabled('#batchApply')
        t.click('#batchStep2')
        t.get_by_label('第 2 列单位').select_option('g/L')
        t.get_by_label('第 3 列对应字段').select_option('neu')
        t.get_by_label('第 3 列单位').select_option('10^9/L')
        t.click('#batchSkipUnknown')
        assert t.get_by_label('第 4 列对应字段').input_value()=='__skip__'
        t.check('#batchDropInvalid');t.click('#batchApply');t.wait_for_selector('#batchPreview table',state='attached')
        assert t.evaluate("batchRows[0].payload.data.age===42 && batchRows[1].issues.length===1 && batchRows[2].payload.data.neu===1.8")
        assert 'discard' not in t.inner_text('#batchPreview')
        t.click('#batchLines summary')
        t.get_by_label('评估原表第 4 行').uncheck()
        t.check('#batchConfirmed');t.click('#batchRun');t.wait_for_selector('#batchResults table')
        assert t.evaluate("batchOutput[0].result && batchOutput[1].result && batchOutput[2].skip")
        t.click('#batchStep2')
        t.get_by_label('第 3 列对应字段').select_option('__skip__')
        assert t.is_disabled('#batchRun') and not t.is_visible('#batchResultsCard')
        t.click('#batchApply');t.wait_for_selector('#batchPreview table',state='attached')
        assert t.evaluate("!('neu' in batchRows[0].payload.data)")
        # Candidate units come from all numeric rows, never system defaults.
        t.locator('#batchFile').set_input_files({'name':'synthetic-units.csv','mimeType':'text/csv','buffer':b'Age,HGB,ALB,SCr,CRP,GLU\n42,12.1,38,0.8,2,95\n44,13.3,42,1.0,10,100\n46,14.2,45,1.1,3,110\n'})
        t.click('#batchParse');t.wait_for_selector('#batchMapping table')
        t.get_by_label('第 2 列单位').wait_for()
        assert '数值量级候选：g/dL' in t.inner_text('#batchMapping')
        assert all(t.get_by_label('第 '+str(i)+' 列单位').input_value()=='' for i in range(2,7))
        assert t.is_disabled('#batchApply')
        dialogs=[]
        def cancel_units(d):
            dialogs.append(d.message);d.dismiss()
        t.once('dialog',cancel_units);t.click('#batchFillNative')
        assert 'HGB → g/dL' in dialogs[0] and 'ALB → g/L' in dialogs[0] and 'SCr → mg/dL' in dialogs[0]
        assert 'CRP →' not in dialogs[0] and 'GLU →' not in dialogs[0]
        assert t.get_by_label('第 2 列单位').input_value()==''
        t.once('dialog',lambda d:d.accept());t.click('#batchFillNative')
        assert [t.get_by_label('第 '+str(i)+' 列单位').input_value() for i in range(2,7)]==['g/dL','g/L','mg/dL','','']
        assert t.is_disabled('#batchApply')
        t.get_by_label('第 5 列对应字段').select_option('__skip__')
        t.get_by_label('第 6 列对应字段').select_option('__skip__')
        t.click('#batchApply');t.wait_for_selector('#batchPreview table',state='attached')
        assert t.evaluate("batchRows[0].payload.data.HB0===12.1 && batchRows[0].payload.units.HB0==='g/dL' && batchRows[0].payload.units.Cr0==='mg/dL'")
        assert t.is_disabled('#batchRun')
        t.check('#batchConfirmed');t.click('#batchRun');t.wait_for_selector('#batchResults table')
        assert t.evaluate("batchOutput.every(x=>!!x.result)")
        assert t.evaluate("batchOutput[0].result.converted.HB0===121 && batchOutput[0].result.converted.Cr0===70.72")
        t.click('#batchStep2')
        t.get_by_label('第 2 列单位').select_option('g/L')
        assert t.is_disabled('#batchRun') and not t.is_visible('#batchResultsCard')
        # Mixed units / outlier and conflicts are not included in bulk fill.
        t.locator('#batchFile').set_input_files({'name':'synthetic-conflicts.csv','mimeType':'text/csv','buffer':b'HGB,ALB[g/L],SCr\n120,4.1,90\n130,4.2,80\n12,4.3,100\n'})
        t.click('#batchParse');t.wait_for_selector('#batchMapping table')
        assert '表头声明 g/L，数值量级更接近 g/dL' in t.inner_text('#batchMapping')
        assert t.get_by_label('第 1 列单位').input_value()=='' and t.get_by_label('第 2 列单位').input_value()==''
        t.once('dialog',lambda d:d.accept());t.click('#batchFillNative')
        assert [t.get_by_label('第 '+str(i)+' 列单位').input_value() for i in range(1,4)]==['','','µmol/L']
        assert t.is_disabled('#batchApply')
        # Multi-sheet Excel, header row selection, and case-insensitive aliases.
        w=Workbook();w.active.title='Readme';w.active.append(['Synthetic description'])
        sh=w.create_sheet('Patients');sh.append(['Synthetic title']);sh.append(['Age','HGB (g/L)','Sex']);sh.append([50,125,'Male'])
        f=io.BytesIO();w.save(f)
        t.locator('#batchFile').set_input_files({'name':'synthetic.xlsx','mimeType':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','buffer':f.getvalue()})
        t.click('#batchParse');t.wait_for_selector('#batchMapping table')
        t.click('#batchStep1')
        t.select_option('#batchSheet','1');t.wait_for_selector('#batchMapping table')
        t.click('#batchStep1')
        t.fill('#batchHeader','2');t.click('#batchParse');t.wait_for_selector('#batchPreview table',state='attached')
        assert t.evaluate("batchRows[0].row===3 && batchRows[0].payload.data.age===50 && batchRows[0].payload.data.sex==='M'")
        t.set_viewport_size({'width':390,'height':844})
        assert t.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
        assert not errors,errors
        b.close()
    print('Mapping browser checks passed: Age, unknown column, missing unit, explicit mapping/skip, per-cell warning, row exclusion, invalidate, unit scale suggestions/confirm/conflicts, XLSX sheet/header, mobile')
if __name__=='__main__':main()
