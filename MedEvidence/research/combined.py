"""Research-only, traceable single-source rules. No pooling or inferred history."""
from decimal import Decimal as D
from research.reference import gfr_category

# title, required fields, source, link, explicit eligibility confirmation
RULES={
'E01':('阴离子间隙估算','na cl co2','Mayo Clinic Laboratories · ELPSR，不计钾','https://www.mayocliniclabs.com/test-catalog/overview/113632','已核对同次血清生化，检验机构允许 TCO₂ 近似代替碳酸氢根，未混用血气数据'),
'P01':('球蛋白估算','tp ALB0','Clinical Methods · Serum Albumin and Globulin','https://www.ncbi.nlm.nih.gov/books/NBK204/','同次血清标本，非血浆总蛋白'),
'P02':('白蛋白与球蛋白比值','ALB0 glob','MedlinePlus · A/G Ratio','https://medlineplus.gov/lab-tests/total-protein-and-albumin-globulin-a-g-ratio/','同次血清标本，GLB 来自检验报告，单位已核对'),
'B01':('总维生素 B12 初筛','b12','NICE NG239 · 表 1','https://www.nice.org.uk/guidance/ng239/chapter/Recommendations','非孕成人，初筛总 B12，医生已核实本地检测切点适用，无近期补充或笑气等干扰'),
'K02':('联合估算肾小球滤过率','Cr0 cys','CKD-EPI 2021 · Inker 等 NEJM，PMID 34554658','https://www.kidney.org/professionals/ckd-epi-creatinine-cystatin-equation-2021','已选肾功能专项，同次标准化 SCr、CysC，医生已确认适用'),
'H02':('贫血形态','HB0 mcv','MSD 专业版 · 贫血评估','https://www.msdmanuals.com/professional/hematology/approach-to-the-patient-with-anemia/evaluation-of-anemia',''),
'T01':('转铁蛋白饱和度计算','fe tibc','Mayo Clinic Laboratories · SAT 2503','https://www.mayocliniclabs.com/test-catalog/Overview/2503',''),
'I03':('IBD 贫血与铁代谢','HB0 ferr tsat','ECCO 2024 · 贫血章节','https://doi.org/10.1093/ecco-jcc/jjad108','已选贫血专项，成人 IBD 患者，医生确认有炎症并核对近期补铁等干扰'),
'D01':('非高密度脂蛋白胆固醇','tc hdl','中国血脂管理指南 2023','https://pmc.ncbi.nlm.nih.gov/articles/PMC10568545/',''),
'D02':('低危人群血脂分层','tc tg hdl ldl','中国血脂管理指南 2023 · 表 4','https://pmc.ncbi.nlm.nih.gov/articles/PMC10568545/','中国成人，空腹采样，医生已确认属于 ASCVD 一级预防低危人群'),
'G01':('空腹血糖与糖化血红蛋白','glu a1c','ADA 2026 · 表 2.1、2.2','https://doi.org/10.2337/dc26-S002','非孕、未诊断糖尿病的成人，空腹至少 8 小时的静脉血浆 GLU，HbA1c 已标准化且无已知干扰'),
'L02':('疑似药物性肝损伤的生化模式','alt alp','AASLD 2023 · DILI 实践指导','https://pmc.ncbi.nlm.nih.gov/articles/PMC9936988/','医生确认疑似药物性肝损伤，基线肝酶正常，发病初次结果及对应上限已核实'),
'C01':('凝血时间组合提示','pt_sec aptt','ARUP Consult · 凝血时间延长评估','https://arupconsult.com/content/prolonged-clotting-time-evaluation','')
}

from research.extended import RULES as EXTRA, extend, iron_issue
from research import hepatitis, cardiorenal
RULES.update(cardiorenal.RULES)
RULES.update(EXTRA)
RULES.update(hepatitis.RULES)

def catalog():
    return [dict(id=k,title=t,keys=keys.split(),source=s,url=u,gate=g,extra=cardiorenal.EXTRA.get(k,"").split(),grade=hepatitis.GRADES.get(k) or cardiorenal.GRADES.get(k),any_input=k in ("N01","D03"))
            for k,(t,keys,s,u,g) in RULES.items()]

def analyze(d,ranges,checked,primary):
    if not isinstance(checked,list) or not set(checked)<=RULES.keys(): raise ValueError
    if {'L03','L04'}<=set(checked) or {'D02','D03'}<=set(checked) or {'G01','E02'}<=set(checked):
        raise ValueError
    cardiorenal.validate(d)
    if 'K04' in checked and {'D02','D03'}.intersection(checked): raise ValueError
    if 'G01' in checked and d.get('dm','no')!='no': raise ValueError
    if 'E02' in checked and set(checked)&cardiorenal.RULES.keys(): raise ValueError
    results=[]
    def add(k,doc,patient,**details):
        results.append(dict(id=k,doctor=doc,patient=patient,**details))
    def ready(k):
        return (not RULES[k][4] or k in checked) and all(d.get(j,0)>0 for j in RULES[k][1].split())
    def dec(k): return D(str(d[k]))
    def upper(k):
        v=ranges.get(k,[None,None])[1]
        return D(str(v)) if v else None
    if ready('E01'):
        gap=dec('na')-dec('cl')-dec('co2')
        add('E01',f'AG ≈ Na − (Cl + TCO₂) = {gap:f} mmol/L。不计钾，未校正白蛋白。按本院同口径区间复核，不能单独判断酸碱失衡。',
            f'按三项血液指标估算的阴离子间隙约为 {gap:f} mmol/L。需结合检验方法和其他检查解读。')
    if ready('P01') and d['tp']>d['ALB0']:
        glb=dec('tp')-dec('ALB0')
        add('P01',f'估算 GLB = TP − ALB = {glb:f} g/L，不覆盖原单数值。',f'用总蛋白和白蛋白相减，估算球蛋白为 {glb:f} g/L。')
    if ready('P02') and ('tp' not in d or d['tp']>max(d['ALB0'],d['glob'])):
        ratio=dec('ALB0')/dec('glob')
        add('P02',f'A/G = ALB ÷ GLB ≈ {ratio:.2f}。结合本机构参考区间解释。',f'白蛋白与球蛋白的比值约为 {ratio:.2f}。单项结果不能确定病因。')
    if ready('B01') and d.get('age',0)>=18:
        label='低于缺乏切点' if d['b12']<180 else '结果不确定，存在缺乏可能' if d['b12']<=350 else '缺乏可能性较低'
        add('B01',f"总 B12 {d['b12']} pg/mL，{label}。结合症状及本地检测标准复核。",'维生素 B12 初筛显示'+label+'。请结合症状咨询医生。')
    if ready('K02') and 'K' in primary:
        female=d['sex']=='F'
        x=d['Cr0']/88.4/(0.7 if female else 0.9)
        y=d['cys']/0.8
        v=(135*min(x,1)**(-0.219 if female else -0.144)*max(x,1)**-0.544*
           min(y,1)**-0.323*max(y,1)**-0.778*0.9961**d['age']*(0.963 if female else 1))
        code,label=gfr_category(v)
        shown=next(('低于'+str(b) for b in (15,30,45,60,90) if v<b and round(v,1)==b),f'{v:.1f}')
        msg=f'{shown} mL/min/1.73 m²，{code} · {label}。'
        add('K02','eGFRcr-cys 约 '+msg+'与肌酐单项结果分列，不取平均。'+('请复核青年公式。' if d['age']<=25 else ''),
            '用两种血液指标估算的过滤能力约为 '+msg+'不能单凭本次估算确定慢性肾病。',
            gfr=dict(value=shown,code=code,label=label))
    anemia=primary.get('H') in ('mild','moderate','severe')
    adult=d.get('age',0)>=18
    if ready('H02') and anemia and adult:
        shape='小细胞性' if d['mcv']<80 else '大细胞性' if d['mcv']>100 else '正细胞性'
        add('H02',f"Hb 达到贫血分级，MCV {d['mcv']} fL，呈{shape}改变。形态不能确定病因。",
            '血红蛋白偏低，红细胞平均体积'+{'小细胞性':'偏小','大细胞性':'偏大','正细胞性':'在常见范围内'}[shape]+'。不能单凭大小判断是否缺铁。')
    iron_valid=not iron_issue(d)
    if iron_valid and ready('T01') and d['fe']<=d['tibc']:
        ts=100*dec('fe')/dec('tibc')
        add('T01',f'Fe ÷ TIBC × 100% = {ts:.1f}%。仅作核对，保留原单 TSAT。',f'转铁蛋白饱和度估算为 {ts:.1f}%。单项不能确定是否缺铁。')
    if iron_valid and ready('I03') and anemia and adult and d['tsat']<16 and d.get('fe',0)<=d.get('tibc',float('inf')):
        if 30<=d['ferr']<=100:
            add('I03','炎症背景下，Ferritin 30–100 µg/L、TSAT <16%，考虑缺铁与慢性病贫血并存的可能。','铁利用可能受炎症影响，也可能同时缺铁，需医生进一步判断。',summary='炎症背景下，考虑缺铁与慢性病贫血并存的可能。')
        elif d['ferr']>100:
            add('I03','炎症背景下，Ferritin >100 µg/L、TSAT <16%，符合慢性病贫血的实验室组合，需排查其他病因。','贫血可能与炎症影响铁的利用有关，还需结合其他检查。',summary='符合慢性病贫血的实验室组合，需排查其他病因。')
    lipid_ok=ready('D01') and d['tc']>=d['hdl']
    if lipid_ok:
        nh=dec('tc')-dec('hdl')
        add('D01',f'non-HDL-C = TC − HDL-C = {nh:f} mmol/L。控制目标取决于个人风险。',f'非高密度脂蛋白胆固醇为 {nh:f} mmol/L，合适的目标取决于个人心血管风险。')
    if ready('D02') and lipid_ok and adult and d['ldl']<=d['tc']:
        def grade(x,a,b):
            return '升高' if x>=D(b) else '边缘升高' if x>=D(a) else '未达升高切点'
        values=[('TC',grade(dec('tc'),'5.2','6.2')),('TG',grade(dec('tg'),'1.7','2.3')),
                ('LDL-C',grade(dec('ldl'),'3.4','4.1')),('non-HDL-C',grade(nh,'4.1','4.9')),
                ('HDL-C','降低' if dec('hdl')<1 else '未达降低切点')]
        msg='，'.join(k+' '+v for k,v in values)
        add('D02',msg+'。低危参考标准不等于治疗目标。','按低危人群标准，'+msg+'。请结合个人病史解读。')
    if ready('G01') and adult and not anemia:
        def band(x,a,b): return 2 if x>=b else 1 if x>=a else 0
        a,b=band(d['glu'],5.6,7),band(d['a1c'],5.7,6.5)
        labels=['未达升高切点','糖尿病前期范围','达到糖尿病检验切点']
        note='两项分层不一致，需复核。' if a!=b else ''
        add('G01',f'空腹 GLU {labels[a]}，HbA1c {labels[b]}。'+note+'仅筛查高血糖，不排除低血糖或替代诊断。',
            f'空腹血糖{labels[a]}，糖化血红蛋白{labels[b]}。'+note+'请由医生结合症状和检测条件确认。',discordant=a!=b)
    if ready('L02') and upper('alt') and upper('alp'):
        a,b=dec('alt')/upper('alt'),dec('alp')/upper('alp')
        if a>1 or b>1:
            ratio=a/b
            shape='肝细胞型' if ratio>=5 else '胆汁淤积型' if ratio<=2 else '混合型'
            add('L02',f'R = (ALT/ULN) ÷ (ALP/ULN) ≈ {ratio:.3f}，按未舍入值为{shape}。不能据此确定药物因果关系。',
                '这组肝酶的变化需要医生结合用药史进一步核对，不能直接判定由药物引起。')
    if ready('C01') and upper('pt_sec') and upper('aptt'):
        prolonged=[n for k,n in [('pt_sec','PT'),('aptt','APTT')] if dec(k)>upper(k)]
        if prolonged:
            add('C01','、'.join(prolonged)+' 超过本次上限。请核对抗凝药、采样与标本处理情况。','部分凝血时间延长，可能受用药或采样影响，需结合病史复核。')
    extend(d,ranges,checked,anemia,add)
    hepatitis.assess(d,ranges,checked,add)
    cardiorenal.assess(d,checked,primary,add)
    return results
