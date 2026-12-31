import sys,threading,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app import app
from werkzeug.serving import make_server
from playwright.sync_api import sync_playwright
srv=make_server('127.0.0.1',0,app)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 t=b.new_page(viewport={'width':1380,'height':910})
 t.set_default_timeout(4000)
 t.on('pageerror',lambda e:print('ERROR',e))
 t.goto(f'http://127.0.0.1:{srv.server_port}/?view=entry')
 t.click('#demo')
 assert t.locator('#labs input').evaluate_all('els=>els.length===213 && els.every(e=>e.value!=="")')
 assert t.locator('#riskFields input,#riskFields select').evaluate_all('els=>els.every(e=>e.value!=="")')
 assert t.locator('#match input:checked').count()==12
 assert not t.is_checked('#confirm')
 assert not t.locator('#populationFields .regionLegend').count()
 assert t.evaluate('payload().data.homeRegion==="cn_e" && payload().data.careRegion==="cn_e"')
 if '--entry-preview' in sys.argv:
    t.locator('#populationFields').locator('..').screenshot(path=str(Path(__file__).resolve().parents[1]/'samples'/'region.png'))
 for term in ('Hb','CRP','SCr','LYM#','MONO#','Perianal skin tags'):
    assert term in t.inner_text('#entry')
 t.screenshot(path=str(Path(tempfile.gettempdir())/'med-first.png'))
 t.check('#confirm')
 t.click('#run')
 t.wait_for_selector('#go')
 assert t.evaluate('result.pending.length===0 && result.problems.length===0 && result.combined.length>=12')
 print(t.inner_text('#analysis')[:260])
 assert '距阈值' in t.inner_text('#analysis')
 assert 'TreeSHAP' in t.inner_text('#analysis')
 assert 'IFX 多变量分布偏离' in t.inner_text('#analysis')
 t.click('#go')
 t.click('#shortDoc')
 assert '原始输入与参考区间' not in t.inner_text('#report') and '常规检验' in t.inner_text('#report')
 if '--samples' in sys.argv:
    t.pdf(path=str(Path(__file__).resolve().parents[1]/'samples'/'brief.pdf'),format='A4',print_background=True)
 t.click('#doc')
 brief=t.locator('#report .brief')
 assert '未来 10 年首次心血管事件风险' in brief.inner_text() and '3.5%' in brief.inner_text()
 assert 'TSAT 10%' in brief.inner_text() and brief.locator('.summaryCues .attention').count()==3
 assert brief.locator('.metrics .attention').count()==2 and not brief.locator('.marked').count()
 assert '低于主模型分类阈值 57%' in brief.locator('.metrics .attention').first.inner_text()
 assert brief.locator('.metrics .favorable').count()==5 and '超出参考范围' not in brief.inner_text()
 assert brief.locator('.metrics + .summaryCues').count()==1
 tables=t.locator('#report .labReport')
 assert tables.count()==2 and tables.last.locator('tbody tr').count()==71
 for media in ['print','null']:
    t.emulate_media(media=media)
    for table in tables.all():
        assert table.evaluate('''el=>[1,2,3,4].every(i=>new Set([...el.rows].map(r=>r.cells[i].getBoundingClientRect().right)).size===1)''')
 if '--samples' in sys.argv:
    base=Path(__file__).resolve().parents[1]/'samples'
    brief.screenshot(path=str(base/'overview.png'))
    tables.first.screenshot(path=str(base/'lab-table.png'))
 panel=t.locator('#report [data-study=I]')
 assert panel.locator('.bar:visible').count()==3
 assert panel.locator('.ifxfold').count()==4
 assert not panel.locator('[data-fold=range]').evaluate('el=>el.open')
 if '--ifx-preview' in sys.argv:
    panel.locator('.ifxparts').screenshot(path=str(Path(__file__).resolve().parents[1]/'samples'/'ifx-folds.png'))
 import io,pypdf
 pdf=''.join(pg.extract_text() for pg in pypdf.PdfReader(io.BytesIO(t.pdf(format='A4'))).pages)
 assert 'UA_Cr' in pdf and 'NI_Index' in pdf and '200次' in ''.join(pdf.split())
 assert panel.locator('.bar:visible').count()==3
 panel.locator('[data-fold=shap] summary').click()
 assert panel.locator('.bar:visible').count()==13
 doctor=t.inner_text('#report')
 for term in ('TreeSHAP','NI_Index','UA_Cr','ALB','论文图 3C','第 52 周黏膜愈合预测概率','G1 · 正常或偏高','SCr','偏低'):
    assert term in doctor, term
 assert '肛周皮赘' not in doctor and 'predicted response' not in doctor
 if '--samples' in sys.argv:
    sample=Path(__file__).resolve().parents[1]/'samples'
    sample.mkdir(exist_ok=True)
    t.pdf(path=str(sample/'doctor.pdf'),format='A4',print_background=True)
 t.click('#pt')
 if '--samples' in sys.argv:
    t.pdf(path=str(sample/'patient.pdf'),format='A4',print_background=True)
 assert '黏膜愈合' in t.inner_text('#report') and 'TreeSHAP' not in t.inner_text('#report')
 assert '多变量分布偏离' not in t.inner_text('#report')
 assert len(t.pdf(format='A4'))>10000
 assert '肾脏过滤能力正常或偏高' in t.inner_text('#report')
 t.click('[data-page=entry]')
 t.select_option('#unitHB0','g/dL'); t.fill('#HB0','11.5')
 t.fill('#loHB0','12');t.fill('#hiHB0','15')
 t.select_option('#unitCr0','mg/dL');t.fill('#Cr0','1.0')
 t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 converted=t.inner_text('#analysis')
 assert '11.5 g/dL → 115 g/L' in ' '.join(converted.split()) and '偏低' in converted and 'G2 · 轻度降低' in converted
 t.click('#back');t.select_option('#unitCr0','µmol/L')
 t.click('#theme')
 t.set_viewport_size({'width':390,'height':844})
 assert t.evaluate('document.documentElement.scrollWidth<=390')
 t.click('[data-page=entry]')
 t.fill('#Cr0','');t.fill('#loCr0','');t.fill('#hiCr0','')
 t.click('[data-page=report]')
 assert '暂无有效结果' in t.inner_text('#report')
 t.click('[data-page=entry]');t.check('#confirm');t.click('#run')
 t.wait_for_selector('#go')
 assert t.inner_text('#analysis').count('暂停')==2
 for key in ('I','K'):
    panel=t.locator('#analysis [data-study="'+key+'"]')
    assert '待补 SCr' in panel.inner_text()
    assert panel.locator('.studyfacts>div').count()==4
 t.click('#back');t.fill('#Cr0','999');t.check('#confirm');t.click('#run')
 t.wait_for_selector('#go');t.click('#back');t.click('#verified')
 t.wait_for_selector('#go');t.click('#go')
 panel=t.locator('#report [data-study=I]')
 assert panel.locator('[data-fold=range]').evaluate('el=>el.open')
 panel.locator('[data-fold=range] summary').click()
 assert panel.locator('.ifxalert').is_visible() and 'SCr' in panel.locator('.ifxalert').inner_text()
 assert t.evaluate('rareDomain({available:true,knn:95,mahal:11})&&!rareDomain({available:true,knn:94,mahal:94})')
 assert t.evaluate('document.documentElement.scrollWidth<=390')
 t.click('#pt')
 assert '已隐藏预测' in t.inner_text('#report')
 t.reload();t.click('#routine')
 t.check('#showrange');t.fill('#wbc','12');t.fill('#hiwbc','10')
 t.fill('#findLab','钾');t.fill('#pot','4');t.fill('#lopot','3.5');t.fill('#hipot','5')
 t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 assert '超出所填范围 1 项' in t.inner_text('#analysis') and '范围内 1 项' in t.inner_text('#analysis')
 t.click('#go');t.click('#pt')
 assert '白细胞计数' in t.inner_text('#report')
 t.click('[data-page=entry]');t.fill('#findLab','LYM#');t.fill('#Lyn0','13')
 t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 assert '白细胞分类绝对计数' in t.inner_text('#analysis')
 t.reload();t.click('#routine')
 for k,v in [('tc','6.4'),('hdl','1.2'),('tg','2.3'),('ldl','4.2')]:
    t.fill('#findLab',k);t.fill('#'+k,v)
 assert t.is_disabled('#gateD02')
 t.fill('#age','45');t.check('#gateD02');t.check('#confirm');t.click('#run')
 t.wait_for_selector('#go')
 assert 'non-HDL-C = TC − HDL-C = 5.2' in t.inner_text('#analysis')
 assert '中国血脂管理指南 2023' in t.inner_text('#analysis')
 t.click('#go');t.click('#pt')
 assert '非高密度脂蛋白胆固醇' in t.inner_text('#report')
 t.click('#doc')
 if '--samples' in sys.argv:
    t.locator('#banner').evaluate("el=>el.textContent='合成血脂示例 · 仅供科研演示'")
    t.pdf(path=str(sample/'lipids.pdf'),format='A4',print_background=True)
 t.set_viewport_size({'width':1380,'height':960})
 t.click('[data-page=study]')
 t.wait_for_selector('#method')
 assert '0.759' in t.inner_text('#study')
 t.select_option('#method','margin')
 assert '9.5%' in t.inner_text('#studyCurve')
 t.click('[data-cohort="0"]')
 assert '0.533' in t.inner_text('#compare')
 t.click('[data-cohort="1"]')
 if '--samples' in sys.argv:
    t.screenshot(path=str(sample/'domain.png'),full_page=True)
 assert '46.0%' in t.inner_text('#compare')
 t.reload();t.click('#bloodDemo')
 t.check('#gateW01');t.check('#gateW02');t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 for term in ['中度中性粒细胞减少','轻度嗜酸性粒细胞增多','RDW-CV']:
    assert term in t.inner_text('#analysis'),term
 t.click('#go');t.click('#pt')
 assert '大小差异偏大' in t.inner_text('#report')
 assert 'RDW-CV' not in t.inner_text('#report')
 t.reload();t.click('#hepDemo')
 assert t.is_enabled('#gateL04') and t.is_enabled('#gateL05')
 t.check('#gateL04')
 assert t.is_disabled('#gateL03')
 t.check('#gateL05');t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 t.click('#go')
 for term in ['58.19','0.75','中风险组','本地上限 40','研究待审']:
    assert term in t.inner_text('#report'), term
 assert t.locator('#report .formula').count()==2
 if '--hep-preview' in sys.argv:
    t.locator('#report').screenshot(path=str(Path(__file__).resolve().parents[1]/'samples'/'hepatitis.png'))
 t.click('#pt')
 assert '不能判断现在是否患癌' in t.inner_text('#report')
 if '--hep-preview' in sys.argv:
    t.click('#theme')
    t.locator('#report').screenshot(path=str(Path(__file__).resolve().parents[1]/'samples'/'hepatitis-patient.png'))
    t.click('#theme')
 assert '58.19' not in t.inner_text('#report') and 'log₁₀' not in t.inner_text('#report')
 t.set_viewport_size({'width':390,'height':840})
 t.click('#theme')
 assert t.evaluate('document.documentElement.scrollWidth<=390')
 t.click('#doc')
 assert t.evaluate('document.documentElement.scrollWidth<=390')
 t.reload();t.click('#riskDemo')
 for k in ['V01','K03','K04','G02']:t.check('#gate'+k)
 t.check('#confirm');t.click('#run');t.wait_for_selector('#go');t.click('#go')
 for word in ['P1 · 同国','P3 · 跨洲','Framingham','KFRE','G3b · A3','4 / 5','非北美','未本地校准']:
    assert word in t.inner_text('#report'),word
 assert t.evaluate('document.documentElement.scrollWidth<=390')
 t.set_viewport_size({'width':1380,'height':960})
 assert t.locator('#report .studyunit').count()==31
 for field in ['careRegion','homeRegion']:
    assert t.input_value('#'+field+'Group')=='亚洲 · 东亚'
    assert t.input_value('#'+field)=='cn'
    assert t.input_value('#'+field+'Area')=='cn_e'
    assert t.locator('#'+field+'Area option').all_text_contents()==['大区不详','华北','东北','华东','华中','华南','西南','西北','香港','澳门','台湾']
 assert t.locator('#report [data-study]').count()==6
 t.locator('#report .related .rowdetail summary').first.click()
 assert t.locator('#report .related .rowdetail[open] .studyfacts').is_visible()
 t.locator('#report .related .rowdetail summary').first.click()
 for panel in t.locator('#report .studyunit').all():
    assert panel.locator('.studyfacts>div').count()==4 and '适用条件' in panel.text_content() and panel.text_content().count('适配说明')==1
 assert '不适用 · 算术公式' in t.locator('#report [data-study=D01]').inner_text()
 assert '未评估' in t.locator('#report [data-study=V01]').inner_text()
 if '--cards' in sys.argv:
    t.locator('#report [data-study=V01]').screenshot(path=str(Path(__file__).resolve().parents[1]/'samples'/'study-example.png'))
 assert '重度升高' in t.locator('#report .metrics .marked').inner_text()
 if '--risk-preview' in sys.argv:
    t.locator('#report .brief').screenshot(path=str(Path(__file__).resolve().parents[1]/'samples'/'risk.png'))
 t.click('#pt')
 for word in ['未来 10 年','透析或肾移植','腰围','重度升高']:
    assert word in t.inner_text('#report'),word
 assert 'exp(' not in t.inner_text('#report')
 assert 'P3 ·' not in t.inner_text('#report') and '实际适用性' in t.inner_text('#report')
 t.click('[data-page=entry]');t.select_option('#careRegionArea','mo')
 assert t.evaluate('payload().data.careRegion==="mo" && payload().data.homeRegion==="cn_e"')
 t.select_option('#careRegionGroup','亚洲 · 东南亚')
 assert t.is_hidden('#careRegionArea') and not t.input_value('#careRegionArea')
 assert t.locator('#careRegion option[value=sg]').count()==1 and not t.locator('#careRegion option[value=cn]').count()
 t.select_option('#careRegionGroup','')
 assert t.is_disabled('#gateK04')
 t.select_option('#careRegionGroup','美洲 · 北美洲及加勒比');t.select_option('#careRegion','mx')
 assert t.is_disabled('#gateK04')
 t.select_option('#careRegionGroup','亚洲 · 东亚');t.select_option('#careRegion','jp')
 assert t.is_enabled('#gateK04')
 for field in ['careRegion','homeRegion']:t.select_option('#'+field+'Group','美洲 · 北美洲及加勒比')
 t.select_option('#homeRegion','ca')
 t.select_option('#careRegion','ca')
 assert not t.is_checked('#gateK04')
 t.check('#gateV01');t.check('#gateK04');t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 assert 'P2 · 跨国' in t.locator('#analysis [data-study=V01] .studyfacts .popP2').text_content(timeout=2000)
 assert '0.9751 / 0.9240' in t.inner_text('#analysis')
 t.click('[data-page=entry]');t.fill('#dbp','160')
 assert not t.is_checked('#gateK04')
 t.check('#confirm');t.click('#run')
 assert 'DBP' in t.inner_text('#warning')
 t.reload();t.click('#riskDemo');t.fill('#Cr0','80');t.check('#gateK04')
 t.check('#confirm');t.click('#run');t.wait_for_selector('#go');t.click('#go')
 panel=t.locator('#report [data-study=K04]')
 assert '不适用' in panel.inner_text() and '≥60' in panel.inner_text()
 import io,pypdf
 printed=''.join(pg.extract_text() for pg in pypdf.PdfReader(io.BytesIO(t.pdf(format='A4'))).pages)
 printed=''.join(printed.split())
 assert 'KFRE' in printed and '不适用' in printed and '预测稳定性' in printed
 assert '其他研究·未选择' not in printed
 assert panel.locator('strong').count()==0 and panel.locator('.studyfacts>div').count()==4
 if '--cards' in sys.argv:
    panel.screenshot(path=str(Path(__file__).resolve().parents[1]/'samples'/'study-excluded.png'))
 t.click('#pt')
 assert '这次情况不在该方法' in t.inner_text('#report')
 # Plan joint analyses before values exist. Confirmation remains independent.
 t.reload();t.click('#addJoint');t.check('#planV01')
 assert t.is_visible('#tc') and t.is_visible('#hdl') and t.is_visible('#includeV01')
 t.click('#includeV01')
 assert t.is_hidden('#rowV01') and not t.is_checked('#planV01')
 t.click('#routine');t.fill('#findLab','TC');t.fill('#tc','5.3')
 t.click('#includeD01')
 assert t.is_visible('#hdl')
 t.fill('#hdl','1.3')
 t.click('#selection [data-remove=D01]')
 assert t.is_hidden('#rowD01') and t.input_value('#tc')=='5.3'
 t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 assert not t.locator('#analysis [data-study=D01]').count()
 assert not t.evaluate("result.combined.some(i=>i.id==='D01')")
 t.click('#back');t.click('#addJoint');t.check('#planD01')
 t.check('#confirm');t.click('#run');t.wait_for_selector('#go')
 assert t.evaluate("result.combined.some(i=>i.id==='D01')")
 t.reload();t.click('#routine');t.click('#planPanel summary')
 assert t.locator('#plans input').count()==27
 for rule in t.evaluate('rules.map(({id,keys,extra})=>({id,keys,extra}))'):
    t.check('#plan'+rule['id'])
    for key in rule['keys']+rule['extra']:
        assert t.is_visible('#'+key),(rule['id'],key)
    assert not t.evaluate('payload().checked.length')
    t.uncheck('#plan'+rule['id'])
 assert t.locator('#options input:checked').count()==0
 t.click('#routine');t.check('#planV01');t.check('#planG02')
 assert t.locator('#planGaps [data-jump=sbp]').count()==1
 assert t.is_visible('#age') and t.is_visible('#sex') and t.is_visible('#hdl')
 assert t.locator('#labs>div:visible').count()==4
 t.click('#goNeeded')
 if '--samples' in sys.argv:
    t.locator('#planGaps').screenshot(path=str(Path(__file__).resolve().parents[1]/'samples'/'joint-input.png'))
 t.click('#planGaps [data-jump=sbp]')
 assert t.evaluate('document.activeElement.id')=='sbp'
 t.fill('#sbp','128');t.fill('#hdl','1.2');t.fill('#tc','5.2')
 t.fill('#age','45');t.select_option('#sex','F')
 for key in ['bpRx','dm','smoke']:t.select_option('#'+key,'no')
 t.check('#gateV01')
 assert t.evaluate("payload().checked.includes('V01')")
 t.fill('#tc','5.3')
 assert not t.is_checked('#gateV01') and t.is_checked('#planV01')
 t.click('#planPanel summary');t.uncheck('#planG02')
 assert not t.is_visible('#tg') and t.is_visible('#hdl')
 t.click('#includeV01')
 assert not t.is_checked('#planV01') and t.is_hidden('#rowV01')
 t.click('#addJoint');t.check('#planV01')
 assert t.input_value('#tc')=='5.3' and t.is_visible('#hdl')
 t.click('#routine');t.check('#planK04')
 assert t.is_checked('#options input[value=K]') and t.is_visible('#uacr')
 assert t.locator('#planGaps [data-jump=careRegionGroup]').count()==1
 t.uncheck('#options input[value=K]')
 assert not t.is_checked('#planK04')
 t.uncheck('#showrange');t.check('#planH04')
 assert t.is_checked('#showrange') and t.is_visible('#hildh')
 t.click('#planGaps summary');t.click('#planGaps [data-jump=hildh]')
 assert t.evaluate('document.activeElement.id')=='hildh'
 t.click('#routine');t.check('#planN01')
 t.click('#planGaps summary');assert '任选一项' in t.inner_text('#planGaps')
 t.fill('#pot','4');t.fill('#lopot','3.5')
 assert '任选一项' not in t.inner_text('#planGaps')
 t.set_viewport_size({'width':390,'height':844})
 assert t.evaluate('document.documentElement.scrollWidth<=390')
 t.set_viewport_size({'width':1380,'height':960})
 # Only synthetic laboratory configuration is exported, never observations.
 import json
 t.reload();t.click('#routine')
 assert not t.is_checked('#showrange') and t.is_hidden('#loHB0')
 t.check('#showrange');t.fill('#HB0','117');t.fill('#loHB0','120');t.fill('#hiHB0','150')
 t.once('dialog',lambda d:d.accept())
 with t.expect_download() as dl:t.click('#exportRanges')
 path=dl.value.path()
 template=json.loads(path.read_text(encoding='utf8'))
 assert template==dict(format='MedEvidence-ranges-1',rows=[['HB0','g/L',[120,150]]])
 t.reload();t.click('#routine');t.check('#showrange');t.fill('#HB0','118')
 t.once('dialog',lambda d:d.accept())
 t.set_input_files('#rangeFile',path)
 from playwright.sync_api import expect
 expect(t.locator('#loHB0')).to_have_value('120')
 assert t.input_value('#HB0')=='118' and t.input_value('#hiHB0')=='150'
 t.fill('#hiHB0','145');t.set_input_files('#rangeFile',path)
 expect(t.locator('#rangeNotice')).to_contain_text('保留已有')
 assert t.input_value('#hiHB0')=='145'
 t.select_option('#unitHB0','g/dL')
 assert not t.input_value('#loHB0') and not t.input_value('#hiHB0')
 t.set_input_files('#rangeFile',path)
 expect(t.locator('#rangeNotice')).to_contain_text('单位不符')
 assert not t.input_value('#loHB0')
 t.reload();t.click('#demo');t.click('#exportRanges')
 assert '不能导出' in t.inner_text('#rangeNotice')
 b.close()
srv.shutdown()

