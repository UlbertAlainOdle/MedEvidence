"""Black-box release acceptance. Only synthetic test data, isolated Chrome profile."""
from contextlib import contextmanager
from pathlib import Path
import os,sys,subprocess,tempfile,time,urllib.request,socket
from playwright.sync_api import sync_playwright
import pypdfium2 as pdf

base=Path(__file__).resolve().parents[1]
exe=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else base/'release/1.0.0/MedEvidence/MedEvidence.exe'
old=base/'release/0.20.0/MedEvidence/MedEvidence.exe'
with socket.socket() as s:
    s.bind(('127.0.0.1',0))
    port=s.getsockname()[1]
url=f'http://127.0.0.1:{port}'
env={k:v for k,v in os.environ.items() if k.upper() not in ('PYTHONPATH','PYTHONHOME','CONDA_PREFIX','VIRTUAL_ENV')}
env.update(MED_PORT=str(port),PATH=os.environ['SystemRoot']+r'\System32;'+os.environ['SystemRoot'],
           HTTP_PROXY='http://127.0.0.1:1',HTTPS_PROXY='http://127.0.0.1:1',NO_PROXY='127.0.0.1')
@contextmanager
def server(program):
    with tempfile.TemporaryDirectory() as tmp,tempfile.TemporaryFile() as log:
        proc=subprocess.Popen([str(program),'--no-browser'],env=dict(env,USERPROFILE=tmp,LOCALAPPDATA=tmp,APPDATA=tmp),
            cwd=tmp,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            for _ in range(120):
                if proc.poll() is not None:raise RuntimeError('Process exited')
                try:
                    with opener.open(url+'/fields',timeout=1) as response:
                        if response.status==200:break
                except OSError:time.sleep(.4)
            else:raise RuntimeError('Startup timed out')
            yield
        except Exception:
            log.seek(0)
            print(log.read().decode('utf8','replace')[-1600:])
            raise
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=10)

password='Synthetic archive 1.0 test'
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',headless=True)
    t=b.new_page()
    t.set_default_timeout(18000)
    errors=[]
    t.on('pageerror',lambda e:errors.append(str(e)))
    def local(route):
        if route.request.url.startswith(url+'/'):route.continue_()
        else:
            errors.append('external request')
            route.abort()
    t.route('**/*',local)
    def start(version):
        t.goto(url)
        t.wait_for_selector('#home:visible')
        assert version in t.inner_text('#home')
    def archive():
        t.click('nav [data-page=history]');t.click('#historySaveSingle')
        t.fill('#historyPassword',password);t.check('#historyConsent');t.click('#historyCommit')
        t.get_by_text('已加密保存；口令已清除。',exact=True).wait_for()
    def unlock(index,version):
        row=t.locator('#historyList .historyRow').nth(index)
        (row.locator('input') if row.locator('input').count() else t.locator('#historyPassword')).fill(password)
        row.locator('button').first.click()
        t.wait_for_function('v=>archiveOpen?.version===v',arg=version)
        assert t.evaluate('archiveOpen.snapshot.data.HB0>0')
        t.click('#historyLock')
        assert not t.text_content('#historyDetail')
    with server(old):
        start('0.20.0')
        t.click('nav [data-page=entry]');t.click('#demo');t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
        archive()
    with server(exe):
        start('1.0.0')
        t.click('nav [data-page=history]');unlock(0,'0.20.0')
        t.click('nav [data-page=home]');t.click('#openCheck')
        t.wait_for_selector('#checkAgain:enabled',timeout=35000)
        assert t.locator('#checkList b').all_text_contents()==['通过']*5
        t.click('#closeCheck')
        assert t.request.get(url+'/ifx-paper').body().startswith(b'%PDF')
        t.click('nav [data-page=entry]')
        t.click('#demo');t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
        assert t.evaluate('Math.abs(result.results.I.prob-.2547)<.001&&!result.domain.available')
        assert t.request.post(url+'/validation',headers={'Origin':url},data={'pairs':[[.8,1],[.3,0],[.6,0],[.4,1]]}).ok
        t.click('#go')
        for button in ('#shortDoc','#doc','#pt'):
            t.click(button)
            with pdf.PdfDocument(t.pdf(format='A4',print_background=True)) as doc:
                pages=[''.join(page.get_textpage().get_text_bounded().split()) for page in doc]
                assert '1.0.0' in pages[0] and all('合成示例' in p and '未复核' in p for p in pages)
        t.click('nav [data-page=assistant]')
        for mode in ('light','large'):
            t.select_option('#languageMode',mode)
            t.click('#languageRun');t.wait_for_selector('#languageOutput:visible')
            assert '离线模板' in t.inner_text('#languageState')
        archive()
        row=t.locator('#historyList .historyRow').first
        with t.expect_download() as saved:row.get_by_role('button',name='备份密文').click()
        backup=saved.value.path()
        assert 'HB0' not in backup.read_text(encoding='utf8')
        t.once('dialog',lambda d:d.accept());row.locator('button').last.click()
        t.click('#restorePanel summary');t.fill('#restorePassword',password)
        t.once('dialog',lambda d:d.accept());t.set_input_files('#restoreFile',backup)
        t.get_by_text('已恢复加密归档',exact=False).first.wait_for()
        unlock(0,'1.0.0')
        t.reload();t.click('#home [data-open=scan]')
        t.set_input_files('#scanFile',str(base/'samples/ocr.pdf'));t.click('#readPage')
        t.wait_for_selector('#candidates .line')
        assert t.get_by_role('checkbox',name='核对区间 Hb',exact=True).count()==1
        t.once('dialog',lambda d:d.accept())
        with t.expect_download() as csv:t.click('#scanDraft')
        assert 'Hb' in csv.value.path().read_text(encoding='utf-8-sig')
        t.click('nav [data-page=batch]')
        t.set_input_files('#batchFile',dict(name='example.csv',mimeType='text/csv',buffer=b'HB0[g/L],modules\n115,R\n'))
        t.click('#batchParse');t.wait_for_selector('#batchPreview table',state='attached')
        t.check('#batchConfirmed');t.click('#batchRun');t.wait_for_selector('#batchResults tbody tr')
        assert t.evaluate("batchOutput[0].payload.data.HB0===115 && !!batchOutput[0].result")
    with server(exe):
        start('1.0.0');t.click('nav [data-page=history]');unlock(0,'1.0.0')
    with server(old):
        start('0.20.0');t.click('nav [data-page=history]');unlock(1,'0.20.0')
    assert not errors,errors
    b.close()
print('PASS 0.20 upgrade, self-check, IFX, 3 PDFs, templates, encrypted restore, OCR CSV, batch, restart and rollback')
