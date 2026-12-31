import csv,io,sys,threading,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import app
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright

def main():
    s=make_server('127.0.0.1',0,app);threading.Thread(target=s.serve_forever,daemon=True).start()
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='chrome',headless=True)
        t=b.new_page(viewport={'width':1440,'height':960});t.set_default_timeout(20000)
        errors=[];t.on('pageerror',lambda e:errors.append(str(e)))
        t.goto(f'http://127.0.0.1:{s.server_port}');t.click('nav [data-page=entry]')
        t.click('#demo');t.check('#confirm');t.click('#run');t.wait_for_selector('#analysis:visible')
        single=t.evaluate('snapshot');expected=t.evaluate('result')
        assert set(expected['results'])=={'I','K','L','H'},expected['blocked']
        # Same source values, units and ranges; condition flags intentionally absent
        # to exercise the general common/row completion controls.
        keys=[k for k in single['data'] if k not in ('ifx','renal','hb','liver','sex')]
        columns=['Gender','ifx']+[k+'['+single['units'][k]+']' if k in single['units'] else k for k in keys]
        ranges=[(k,i) for k,pair in single['ranges'].items() for i,v in enumerate(pair) if v is not None]
        columns += [('lo:' if i==0 else 'hi:')+k for k,i in ranges]+['excluded','Result']
        vals=[0,'']+[single['data'][k] for k in keys]+[single['ranges'][k][i] for k,i in ranges]+['|'.join(single['excluded']),1]
        # Second case has a source denial, age out of range, and no SCr.
        vals2=vals.copy();vals2[0]=1;vals2[1]='no'
        vals2[2+keys.index('age')]=74
        vals2[2+keys.index('homeRegion')]=''
        # Keep SCr but vary scope; genuine per-row source denial must survive defaults.
        raw=io.StringIO();w=csv.writer(raw);w.writerow(columns);w.writerow(vals);w.writerow(vals2);w.writerow(vals);w.writerow(vals)
        t.click('nav [data-page=batch]')
        t.locator('#batchFile').set_input_files({'name':'synthetic-general.csv','mimeType':'text/csv','buffer':raw.getvalue().encode()})
        t.click('#batchParse');t.wait_for_selector('#batchMapping table')
        assert t.get_by_label('第 1 列对应字段').input_value()=='sex'
        assert t.is_disabled('#batchApply')
        t.get_by_label('第 1 列性别编码').select_option('0F1M')
        assert t.get_by_label('第 '+str(len(columns))+' 列对应字段').input_value()=='__skip__'
        t.click('#batchApply');t.wait_for_selector('#batchPreview table',state='attached')
        assert not t.locator('#batchDefaultModules :checked,#batchCommonGates select').count()
        t.click('#batchAll')
        for k in ('ifx','renal','hb','liver'):
            t.locator('#batchCommonGates [data-context-key="'+k+'"]').select_option(single['data'][k])
        assert not t.locator('#batchPlan [data-context-key="homeRegion"]').count()
        t.evaluate("document.querySelector('#batchJointPlan').closest('details').open=true")
        for k in single['checked']:
            t.locator('#batchJointPlan input[value="'+k+'"]').check()
        t.check('#batchConfirmed');t.click('#batchRun');t.wait_for_selector('#batchResults table')
        actual=t.evaluate('batchOutput[0]')
        assert actual['payload']['data']==single['data'],(set(actual['payload']['data'])^set(single['data']))
        assert actual['payload']['units']==single['units'];assert actual['payload']['ranges']==single['ranges']
        assert set(actual['payload']['checked'])==set(single['checked']),(actual['payload']['checked'],single['checked'],actual['issues'])
        assert actual['result']==expected, {k:(str(actual['result'].get(k))[:500],str(expected.get(k))[:500]) for k in set(actual['result'])|set(expected) if actual['result'].get(k)!=expected.get(k)}
        assert t.evaluate("batchOutput[1].payload.data.ifx==='no' && !batchOutput[1].result.results.I")
        t.click('#validation summary')
        with t.expect_download() as dl:t.click('#outcomeTemplate')
        rows=dl.value.path().read_text(encoding='utf-8-sig').splitlines()
        assert len(rows)==5 and rows[0]=='batch_id,row,healed52'
        def upload(lines):
            t.locator('#outcomeFile').set_input_files(dict(name='out.csv',mimeType='text/csv',buffer=chr(10).join(lines).encode()))
        upload(rows+[rows[1]])
        t.get_by_text('重复行号',exact=False).first.wait_for()
        upload([rows[0],'wrong,2,1'])
        t.get_by_text('批次、原表行号',exact=False).first.wait_for()
        upload([rows[0],rows[1]+'1',rows[2]+'1',rows[3]+'0',rows[4]])
        t.check('#pairOK');t.click('#scoreCohort')
        t.wait_for_selector('#scoreExport')
        assert t.evaluate('summaryData.n===2&&summaryData.excluded.length===2&&summaryData.metrics.auc===0.5')
        assert t.locator('#scoreResults svg').count()==3
        assert t.evaluate("!JSON.stringify(batchArchive()).includes('healed52')")
        t.click('#outcomeClear');assert not t.is_visible('#scoreExport')
        # Full report is the exact same renderer, not a reduced JSON view.
        t.locator('#batchDetail summary').click()
        assert '本次评估摘要' in t.inner_text('#batchDetail')
        assert 'IFX' in t.inner_text('#batchDetail') and '原始输入与参考区间' in t.inner_text('#batchDetail')
        assert t.evaluate('result!==null && snapshot.data.age===42')
        # Independent row plan/context; common selection never overwrites source values.
        t.click('#batchStep3')
        t.locator('#batchRowEditor > summary').click();t.select_option('#batchEditRow','3')
        t.check('#batchRowNoCommon')
        t.locator('#batchRowContext [data-context-key="homeRegion"]').select_option('jp')
        assert t.locator('#batchRowGates [data-context-key="ifx"]').is_disabled()
        t.locator('#batchRowGates [data-context-key="renal"]').select_option('yes')
        t.evaluate("document.querySelector('#batchRowOwnPlan').closest('details').open=true")
        t.check('#batchRowOwnPlan')
        for m in ('I','L','H'):t.locator('#batchRowModules input[value="'+m+'"]').uncheck()
        t.locator('#batchRowModules input[value="K"]').check()
        t.click('#batchRowSave')
        assert t.evaluate("effectiveBatchPayload(batchRows[1]).payload.data.homeRegion==='jp' && effectiveBatchPayload(batchRows[1]).payload.data.ifx==='no' && effectiveBatchPayload(batchRows[1]).payload.modules.join('')==='K'")
        assert t.is_disabled('#batchRun')
        # Same synthetic input, only the batch route may return an unreviewed clipped prediction.
        clipped=vals.copy()
        clipped[2+keys.index('CRP0')]=999
        clipped[2+keys.index('ESR0')]=300
        missing=clipped.copy()
        missing[2+keys.index('Perianal')]=''
        conflict=clipped.copy()
        conflict[2+keys.index('tp')]=1
        raw=io.StringIO()
        csv.writer(raw).writerows([columns,clipped,missing,conflict])
        t.locator('#batchFile').set_input_files(dict(name='clip.csv',mimeType='text/csv',buffer=raw.getvalue().encode()))
        t.click('#batchParse')
        t.get_by_label('第 1 列性别编码').select_option('0F1M')
        t.click('#batchApply')
        t.check('#batchDefaultModules input[value=I]')
        assert t.locator('#batchCommonGates select').count()==1
        assert '肛周皮赘' in t.inner_text('#batchMissing')
        t.locator('#batchCommonGates [data-context-key=ifx]').select_option('yes')
        t.check('#batchConfirmed');t.click('#batchRun');t.wait_for_selector('#batchResults table')
        first=t.evaluate('batchOutput[0]')
        assert first['result']['clips'] and first['result']['results']['I'] and not first['payload']['reviewed']
        assert t.evaluate("batchOutput.slice(1).every(r=>r.result.blocked.I && !r.result.results.I)")
        answer=t.evaluate('''async()=>await (await fetch('/evaluate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(batchOutput[0].payload)})).json()''')
        assert '截断' in answer['blocked']['I']
        assert 'FIB-4' not in t.inner_text('#batchResults thead')
        for step in [1,2,3,4]:
            t.click('#batchStep'+str(step))
            assert t.locator('#batch > .card:visible').count()==1
            assert t.is_visible('#'+t.get_attribute('#batchStep'+str(step),'aria-controls'))
        tr=t.locator('#batchResults tbody tr').first
        assert not tr.locator('td').nth(1).locator('button').count()
        assert '本批次汇报' in t.inner_text('#batchResultCoverage')
        assert '待核对 1 行' in t.inner_text('#batchResultCoverage')
        assert tr.locator('td').first.evaluate("e=>getComputedStyle(e).backgroundColor")==t.locator('#batchResults tbody tr').last.locator('td').first.evaluate("e=>getComputedStyle(e).backgroundColor")
        toggle=tr.locator('.reasonToggle')
        assert toggle.get_attribute('aria-expanded')=='false'
        t.once('dialog',lambda d:d.accept())
        with t.expect_download() as report:t.click('#batchResultCoverage button')
        assert '预测未愈合 1 行' in report.value.path().read_text(encoding='utf-8-sig') or '预测愈合 1 行' in report.value.path().read_text(encoding='utf-8-sig')
        toggle.dblclick()
        assert 'batchDeviation' in tr.get_attribute('class')
        assert toggle.get_attribute('aria-expanded')=='true'
        reason=tr.locator('td').last.inner_text()
        assert '截断差值' in reason and '999' in reason and 'batchDeviation' in tr.get_attribute('class')
        def paired():
            return t.evaluate('''()=>alignOutcomes(["batch_id,row,healed52",...batchOutput.map(r=>cohortId+","+r.row+",0")].join(String.fromCharCode(10)))''')
        baseline=paired()
        assert baseline['pairs']==[[first['result']['results']['I']['prob'],0]] and len(baseline['excluded'])==2
        tr.locator('td').nth(1).dblclick()
        assert paired()==baseline
        assert tr.locator('td').last.inner_text()==reason and not tr.get_attribute('class')
        assert '已信任 1 行' in t.inner_text('#batchResultCoverage')
        assert t.evaluate('batchArchive().records[0].deviationTrusted') and t.evaluate('batchOutput[0].result')==first['result']
        tr.locator('td').nth(1).dblclick()
        assert 'batchDeviation' in tr.get_attribute('class')
        assert paired()==baseline and tr.locator('td').last.inner_text()==reason
        tr.press('Enter')
        assert paired()==baseline and t.evaluate('batchOutput[0].deviationTrusted')
        tr.press('Enter')
        assert paired()==baseline and not t.evaluate('batchOutput[0].deviationTrusted')
        # Include regional gates with a separate synthetic Japan cardiovascular fixture.
        region=('Age,sex,homeRegion,tc[mmol/L],hdl[mmol/L],ldl[mmol/L],tg[mmol/L],glu[mmol/L],sbp,dbp,waist,bpRx,smoke,dm,tgRx,hdlRx,lipidFasting,ldlMethod,proteinuria,exercise,modules\n'
                '50,M,jp,5.5,1.3,3.2,1.8,5.8,140,85,85,no,yes,no,no,no,yes,calculated,no,yes,R\n')
        t.locator('#batchFile').set_input_files({'name':'synthetic-jp.csv','mimeType':'text/csv','buffer':region.encode()})
        t.click('#batchParse');t.wait_for_selector('#batchPreview table',state='attached')
        t.evaluate("document.querySelector('#batchRegionalPlan').closest('details').open=true")
        for key in ('regionalCvd','regionalMets','regionalLipids','regionalHisayama'):
            t.locator('#batchRegionalPlan [data-context-key="'+key+'"]').select_option('yes')
        t.check('#batchConfirmed');t.click('#batchRun');t.wait_for_selector('#batchResults table')
        assert t.evaluate("batchOutput[0].result.regional.length===4 && batchOutput[0].result.regional.filter(x=>x.status==='ok').length>=3")
        # The same local reference range template as the single case: fill only
        # missing ranges with exactly matching source units; never replace a supplied bound.
        t.locator('#batchFile').set_input_files({'name':'synthetic-ranges.csv','mimeType':'text/csv','buffer':'Age,HB0[g/L],Cr0[µmol/L],lo:HB0\n40,125,70,120\n50,130,80,\n'.encode()})
        t.click('#batchParse');t.wait_for_selector('#batchPreview table',state='attached')
        template=json.dumps({'format':'MedEvidence-ranges-1','rows':[['HB0','g/L',[110,160]],['Cr0','mg/dL',[0.6,1.2]]]}).encode()
        t.once('dialog',lambda d:d.dismiss());t.locator('#batchRangeFile').set_input_files({'name':'synthetic-ranges.json','mimeType':'application/json','buffer':template})
        t.wait_for_function("Object.keys(batchRangeTemplate).length===0")
        t.once('dialog',lambda d:d.accept());t.locator('#batchRangeFile').set_input_files({'name':'synthetic-ranges.json','mimeType':'application/json','buffer':template})
        t.wait_for_function("Object.keys(batchRangeTemplate).length===2")
        assert t.evaluate("JSON.stringify(effectiveBatchPayload(batchRows[0]).payload.ranges.HB0)==='[120,null]' && JSON.stringify(effectiveBatchPayload(batchRows[1]).payload.ranges.HB0)==='[110,160]' && !('Cr0' in effectiveBatchPayload(batchRows[1]).payload.ranges)")
        t.set_viewport_size({'width':390,'height':844});assert t.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
        assert not errors,errors
        b.close()
    print('General batch browser regression passed: single vs batch identical full results, 4 specialists, 71 labs, gated joint results, explicit sex codes, outcome excluded, shared and row settings, detailed report, regional modules, reference template exact units and non-overwrite, mobile')
if __name__=='__main__':main()
