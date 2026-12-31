"""Developer walkthrough with synthetic values only. Optional local PDF samples."""
import logging,sys,threading
from pathlib import Path
import pypdfium2 as pdf
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from app import app
logging.getLogger('werkzeug').setLevel(logging.ERROR)
srv=make_server('127.0.0.1',0,app)
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_port}'
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    t=browser.new_page(viewport={'width':1440,'height':1000})
    t.set_default_timeout(6000)
    errors=[]
    t.on('pageerror',lambda e:errors.append(str(e)))
    t.goto(url+'/?view=entry')
    t.click('#demo');t.check('#confirm');t.click('#run');t.click('#go')
    def printed(name):
        data=t.pdf(format='A4',print_background=True,margin=dict(top='12mm',bottom='12mm',left='10mm',right='10mm'))
        with pdf.PdfDocument(data) as doc:
            pages=[page.get_textpage().get_text_bounded() for page in doc]
        text=''.join(''.join(pages).split())
        print(name,len(pages),text[:95],flush=True)
        assert '合成示例' in text and '科研' in text and '1.0.0' in text
        assert '修改数据后需重新确认' not in text
        for number,page in enumerate(pages,1):
            compact=''.join(page.split())
            assert '合成示例' in compact and f'{number}/{len(pages)}' in compact,compact[-120:]
            assert ('未复核' if name=='patient-clipped' else '非正式签署') in compact
        if '--samples' in sys.argv:
            folder=root/'samples'/'v1.0'
            folder.mkdir(exist_ok=True)
            (folder/(name+'.pdf')).write_bytes(data)
        return text
    t.click('.reviewTools summary');t.fill('#reviewCode','SIM-022')
    t.check('#reviewOK');t.click('#reviewSave')
    t.click('nav [data-page=analysis]')
    assert '科研复核已记录' in t.inner_text('#analysis'), 'stale analysis after review'
    t.click('#go')
    full=printed('doctor')
    assert all(x in full for x in ['SIM-022','57%','71.54%','54.5%','12/22','124353','原始输入'])
    t.click('#shortDoc')
    brief=printed('brief')
    assert '原始输入与参考区间' not in brief and '124353' in brief
    t.click('#pt')
    patient=printed('patient')
    assert '复核已记录' in patient and 'SIM-022' not in patient and 'TreeSHAP' not in patient
    assert '25.5%' in patient and '71.54%' not in patient
    t.click('#doc');t.click('.reviewTools summary')
    t.get_by_role('button',name='撤销本次复核').click()
    assert '未复核' in t.text_content('#analysis')
    t.click('nav [data-page=batch]')
    assert '42 岁女性' not in t.inner_text('body')
    t.click('nav [data-page=entry]')
    t.fill('#CRP0','250')
    assert t.evaluate("!result&&!$('confirm').checked&&!$('report').textContent&&!$('analysis').textContent")
    t.check('#confirm');t.click('#run');t.click('#back');t.click('#verified');t.click('#go');t.click('#pt')
    clipped=printed('patient-clipped')
    assert '已隐藏预测' in clipped and '未复核' in clipped and '黏膜愈合模型概率' not in clipped
    assert t.evaluate("!document.querySelector('#report .metrics').innerText.includes('黏膜愈合')")
    assert not errors,errors
    browser.close()
srv.shutdown()
print('Report and review walkthrough passed')

