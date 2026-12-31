"""Run with --real to additionally test installed Qwen weights. Synthetic data only."""
import sys, threading, subprocess
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import local_language as language
from app import app
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright

with patch.object(language,'weights',side_effect=AssertionError('no 14B file access')),patch.object(
        language.subprocess,'run',side_effect=AssertionError('no 14B process')):
    preview=language.patient_draft({'hb':'mild','renal':'G2'})
    assert preview['mode']=='template' and '未部署' in preview['reason']
    assert set(preview['questions'])==set(preview['notes'])=={'hb','renal'}

origin='http://127.0.0.1'
client=app.test_client()
for bad in ({'report':{}},{'report':{'ifx':'positive'}},{'report':{'hb':'mild','name':'abc'}},{'topic':'hb','branch':'above'},{'topic':'labs','branch':None},{'topic':'renal','branch':'text'},
            {'topic':'ifx','data':'synthetic'},{'topic':[]},{'topic':'custom'},{}):
    assert client.post('/local-language',base_url=origin,headers={'Origin':origin},json=bad).status_code==400
assert client.post('/local-language',base_url=origin,json={'topic':'labs'}).status_code==403
with patch.object(language,'status',return_value=''),patch.object(language.subprocess,'run',side_effect=subprocess.TimeoutExpired('test',60)):
    assert language.generate('labs')['reason']=='推理超时'
with patch.object(language,'status',return_value=''),patch.object(language,'cuda_available',return_value=True),patch.object(
        language.subprocess,'run',side_effect=[subprocess.CalledProcessError(1,'gpu'),
        subprocess.CompletedProcess([],0,stdout='{"text":"参考区间如何理解？\\n还要核对什么资料？"}'.encode())]):
    assert language.generate('labs')['device']=='CPU 回退'
with patch.object(language,'status',return_value='测试模板'):
    for topic,branches in language.BRANCHES.items():
        for branch,description in branches.items():
            draft=language.generate(topic,branch)
            assert draft['summary'].startswith(description) and draft['questions'][0].startswith(description)
for bad in ('参考区间是什么意思？','参考区间为123吗？\n怎样理解这次结果？','参考区间需要用药吗？\n怎样理解这次结果？'):
    try: language.validate('labs',bad)
    except ValueError: continue
    raise AssertionError(bad)

if '--branches' in sys.argv:
    for topic,branches in language.BRANCHES.items():
        for branch,description in branches.items():
            draft=language.generate(topic,branch)
            print(topic,branch,draft.get('device'),draft.get('seconds'),draft['questions'][1],flush=True)
            assert draft['mode']=='local' and draft['questions'][0].startswith(description)
            assert language.TOPICS[topic][0] in draft['questions'][1]

with patch.object(language,'status',return_value=''),patch.object(language,'run_worker') as run:
    for output,expected in [('{"hb":"血红蛋白是血液中负责运输氧气的蛋白质。还需核对哪些资料？"}','local'),
                            ('{"hb":"血红蛋白低于正常水平。还需核对哪些资料？"}','template'),
                            ('{"hb":"血红蛋白为123。"}','template'),('{}','template')]:
        run.return_value=(output,'test',1)
        assert language.patient_draft({'hb':'mild'})['mode']==expected

srv=make_server('127.0.0.1',0,app)
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'{origin}:{srv.server_port}'
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    t=browser.new_page()
    t.set_default_timeout(10000)
    errors=[];posts=[]
    t.on('pageerror',lambda e:errors.append(str(e)))
    def inspect(req):
        if not req.url.startswith(url+'/'): errors.append('external request')
        if req.url==url+'/local-language' and req.method=='POST': posts.append(req.post_data_json)
    t.on('request',inspect)
    t.goto(url+'/?view=entry')
    with patch.object(language,'status',return_value='测试缺少权重'):
        t.click('nav [data-page=assistant]')
        t.click('#languageRun')
        t.wait_for_selector('#languageOutput:visible')
        assert '离线模板' in t.inner_text('#languageState')
        assert posts==[{'topic':'labs'}]
        t.click('#languageEntry')
        assert t.locator('#languageQuestions li').count()==0
    t.click('#demo');t.check('#confirm');t.click('#run');t.click('#go')
    article='https://www.wjgnet.com/1007-9327/full/v33/i6/124353.htm'
    assert t.locator('#report a[href="'+article+'"]').count()==1
    before=t.inner_text('#report')
    t.get_by_role('button',name='沟通提纲').click()
    t.select_option('#languageTopic','ifx')
    assert '%' in t.inner_text('#languageFact')
    assert not t.is_checked('#languageCase')
    t.check('#languageCase')
    branch='above' if t.evaluate('result.results.I.positive') else 'below'
    assert t.inner_text('#languageSource')==language.explanation('ifx',branch)
    if '--real' in sys.argv:
        t.click('#languageRun')
        t.wait_for_selector('#languageOutput:visible',timeout=70000)
        print(t.inner_text('#languageState'),t.inner_text('#languageQuestions'))
        assert '本机生成' in t.inner_text('#languageState')
        assert t.locator('#languageQuestions li').count()==2 and posts[-1]=={'topic':'ifx','branch':branch}
        assert t.locator('#languageQuestions li').first.inner_text().startswith(language.BRANCHES['ifx'][branch])
        t.select_option('#languageTopic','labs')
        assert not t.is_checked('#languageCase') and not t.is_visible('#languageCase')
        assert t.locator('#languageQuestions li').count()==0
    t.select_option('#languageMode','large')
    assert t.is_hidden('#languageOutput')
    boxes=t.locator('#languageScope input,#reportExtras input')
    assert boxes.count()>=1
    for box in boxes.all(): box.uncheck()
    assert t.is_disabled('#languageRun')
    t.check('#languageScope input[value=ifx]')
    with patch.object(language,'status',return_value='14B 未安装'):
        t.click('#languageRun')
        t.wait_for_selector('#languageOutput:visible')
        assert '离线模板' in t.inner_text('#languageState')
        assert posts[-1]=={'report':{'ifx':branch}}
        assert language.explanation('ifx',branch) in t.inner_text('#languageQuestions')
        assert t.locator('#languageQuestions a[href="'+article+'"]').count()==1
    t.select_option('#languageMode','light')
    assert t.is_hidden('#languageOutput')
    t.click('#languageBack')
    assert t.is_visible('#report') and t.inner_text('#report')==before
    t.click('#pt')
    t.get_by_role('button',name='患者解读草稿').click()
    t.wait_for_selector('#languageScope input')
    assert t.input_value('#languageMode')=='large'
    count=t.locator('#languageScope input:checked').count()
    with patch.object(language,'status',return_value='14B 未安装'):
        t.click('#languageRun')
        t.wait_for_selector('#languageOutput:visible')
        assert t.locator('#languageQuestions li').count()==count and count>1
        assert '检验单上' in t.inner_text('#patientSynthesis')
        assert '查看依据' in t.inner_text('#languageQuestions')
        assert '医生复核' in t.inner_text('#clinicianChecklist')
        assert '估计概率' in t.inner_text('#patientOverview')
        assert t.locator('#patientSynthesis details').count()>0
    t.click('#languageAudience')
    assert t.is_hidden('#clinicianChecklist') and t.is_hidden('#languageQuestions .draftSource >> nth=0')
    assert t.is_visible('#patientOverview')
    t.click('#languageAudience')
    assert t.is_visible('#clinicianChecklist')
    from research import five_cases as cases
    cases.url=url
    def preview(mod,data,gates=()):
        cases.submit(t,mod,data,gates)
        t.get_by_role('button',name='患者解读草稿').click()
        with patch.object(language,'status',return_value='14B 未安装'):
            t.click('#languageRun')
            t.wait_for_selector('#languageOutput:visible')
        return t.inner_text('#languageOutput')
    text=preview('K',cases.renal,['K02','E01','G01'])
    assert all(v in text for v in ['G3a','G3b','分级不同','GLU 与 HbA1c','不取平均'])
    text=preview('H',cases.anemia,['I03'])
    assert '同时缺铁' in text and '96 g/L' in text and 'ECCO' in text
    with patch.object(language,'status',return_value=''),patch.object(language,'run_worker',
            return_value=('{"hb":"血红蛋白是血液中负责运输氧气的蛋白质。还需核对哪些资料？"}','模拟',1)):
        with t.expect_response(url+'/local-language'):
            t.click('#languageRun')
        t.wait_for_selector('#languageOutput:visible')
        assert '运输氧气' in t.inner_text('#languageQuestions')
        assert '96 g/L' in t.inner_text('#patientOverview')
        assert posts[-1]=={'report':{'hb':'moderate'}}
    text=preview('H',dict(cases.anemia,fe=18),['I03'])
    assert '暂不判断是否缺铁' in text and '同时缺铁' not in text and '96 g/L' in text
    text=preview('',dict(cases.liver,DBIL0=28),['L04','L05','P01','P02'])
    assert '高风险组' not in text and '肝脏弹性检测' in text and '胆红素分量超过' in text
    size=len(posts)
    text=preview('',dict(HB0=112,loHB0=120))
    assert '112' in text and '120' in text and len(posts)==size
    t.click('nav [data-page=entry]')
    assert not t.text_content('#patientOverview') and not t.text_content('#clinicianChecklist')
    ifx_case=dict(age=32,sex='F',ifx='yes',Perianal='1',M0=.53,Lyn0=1.72,PLT0=326,
        HB0=104,ESR0=38,CRP0=18,GGT0=23,IBIL0=5,DBIL0=2.5,ALB0=36,Ca0=2.21,Cr0=65,UA0=248,wbc=1)
    text=preview('I',ifx_case)
    assert '尚无可用结论' in text and '估计概率' not in text
    text=preview('I',dict(ifx_case,wbc=7.1,CRP0=250))
    assert '已隐藏 IFX 预测' in text and '估计概率' not in text
    assert t.locator('#languageScope input[value=ifx]').count()==0
    assert not errors,errors
    browser.close()
srv.shutdown()
print('Local language checks passed')
