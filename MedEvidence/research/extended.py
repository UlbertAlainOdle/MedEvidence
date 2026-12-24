"""Additional research rules. Units are those of the local field registry."""
from math import log10
from decimal import Decimal

RULES={
 'H03':('贫血与红细胞大小差异','HB0 mcv rdw','MSD · Evaluation of anemia','https://www.merckmanuals.com/professional/hematology/approach-to-the-patient-with-anemia/evaluation-of-anemia',''),
 'H04':('贫血与红细胞破坏线索','HB0 ret ldh IBIL0','ARUP · Hemolytic anemias','https://arupconsult.com/content/hemolytic-anemias','成人贫血，同批结果，已排除标本溶血，医生已核实网织红细胞绝对计数也升高'),
 'W01':('中性粒细胞减少分级','neu','EHA 2023 · Neutropenia','https://pmc.ncbi.nlm.nih.gov/articles/PMC10065839/','成人，NEUT# 为核实的 ANC 绝对值，已确认适用本地人群下限（1.5–1.8）'),
 'W02':('嗜酸性粒细胞增多分级','eos','MSD · Eosinophilia','https://www.msdmanuals.com/professional/hematology/eosinophilic-disorders/eosinophilia','成人，已核实 EO# 为绝对计数'),
 'L03':('肝细胞癌治疗前 ALBI 分级','ALB0 tbil','Johnson 等 · JCO 2015 · PMID 25512453','https://pubmed.ncbi.nlm.nih.gov/25512453/','已确诊肝细胞癌的成人，治疗前同次血清检测，已核实胆道梗阻、白蛋白输注等干扰'),
 'N01':('再喂养风险筛查','pot phos mg','NICE CG32 · Box 1','https://www.nice.org.uk/guidance/cg32/chapter/Recommendations','成人开始营养支持前，至少一项有本地参考下限，已核实采样时间与单位'),
 'D03':('ASCVD 风险增强因素','apob hscrp','中国血脂管理指南 2023 · 风险增强因素','https://pmc.ncbi.nlm.nih.gov/articles/PMC10568545/','中国成人，医生已确认 ASCVD 一级预防中危，病情稳定，已排除活动性炎症和感染，至少一项有结果'),
 'E02':('高渗状态评估','na glu urea','JBDS 2023 · HHS','https://pmc.ncbi.nlm.nih.gov/articles/PMC10107355/','成人疑似高血糖高渗状态，同次实测 Na、血浆 GLU 和尿素（非 BUN），均为 mmol/L')
}
DIFF=[('neu','neup','NEUT'),('Lyn0','lymp','LYM'),('M0','monp','MONO'),('eos','eosp','EO'),('bas','basp','BASO')]

def iron_issue(d):
    """TSAT in percent; compare before rounding or applying the I03 branch."""
    if not {'fe','tibc'}<=d.keys(): return None
    if d['tibc']<=0 or d['fe']>d['tibc']:
        return 'TIBC 须大于零且不低于 Fe。请核对单位和同批标本。'
    if 'tsat' not in d: return None
    measured=Decimal(str(d['tsat']))
    calculated=100*Decimal(str(d['fe']))/Decimal(str(d['tibc']))
    if abs(calculated-measured)>2 or (calculated<16)!=(measured<16):
        return (f"TSAT 录入 {measured}%，Fe / TIBC 推算 {calculated:.3f}%。"
                "请复核同批原单和检测方法，已暂停铁代谢判读。")

def audit(d):
    # Conservative data-entry warnings, not laboratory decision limits.
    issues=[]
    iron=iron_issue(d)
    if iron: issues.append((['fe','tibc','tsat'],iron))
    # These tolerances are review triggers, never reference ranges.
    for total,a,b,label,tol in [('tbil','DBIL0','IBIL0','TBIL 与 DBIL + IBIL',1),
                                ('tp','ALB0','glob','TP 与 ALB + GLB',2)]:
        if not {total,a,b}<=d.keys() or max(d[a],d[b])>d[total]: continue
        expected=d[a]+d[b]
        if abs(d[total]-expected)>max(tol,.05*d[total]):
            issues.append(([total,a,b],f'{label} 不一致（{d[total]:g} 与 {expected:g}），请核实同批标本、单位和检测方法。'))
    def compare(k,expected,label,tol):
        if k in d and abs(d[k]-expected)>max(tol,.1*expected):
            issues.append(([k],f'{label} 推算约 {expected:.2f}，录入 {d[k]:g}，请核对单位和同批原单。'))
    if 'wbc' in d:
        for k,p,name in DIFF:
            if p in d:
                compare(k,d['wbc']*d[p]/100,name+'#（WBC × '+name+'%）',.1)
        if sum(d.get(k,0) for k,_,_ in DIFF)>d['wbc']+.1:
            issues.append((['M0','Lyn0','neu','eos','bas'],'分类绝对计数合计超过 WBC，请复核。'))
    if sum(d.get(p,0) for _,p,_ in DIFF)>101:
        issues.append((['M0','Lyn0','neu','eos','bas'],'白细胞分类百分比合计超过 101%，请复核。'))
    if d.get('rbc') and 'hct' in d:
        compare('mcv',10*d['hct']/d['rbc'],'MCV（10 × Hct / RBC）',1)
    if 'HB0' in d:
        if d.get('rbc'): compare('mch',d['HB0']/d['rbc'],'MCH（Hb / RBC）',1)
        if d.get('hct'): compare('mchc',100*d['HB0']/d['hct'],'MCHC（100 × Hb / Hct）',5)
    return issues

def extend(d,ranges,checked,anemia,add):
    if d.get('age',0)<18: return
    def low(k): return ranges.get(k,[None,None])[0]
    def high(k):
        u=ranges.get(k,[None,None])[1]
        return u is not None and u>0 and d.get(k,0)>u
    if anemia and 80<=d.get('mcv',0)<=100 and high('rdw'):
        add('H03',f"贫血伴 MCV {d['mcv']:g} fL、RDW-CV {d['rdw']:g}% 高于本地上限。平均值可能掩盖大小红细胞混合，建议复核血涂片。","红细胞平均大小在常用范围内，但大小差异偏大。医生可通过血涂片进一步判断。")
    bili_ok=all(d.get(k,0)<=d.get('tbil',float('inf')) for k in ('DBIL0','IBIL0'))
    if anemia and 'H04' in checked and bili_ok and all(map(high,['ldh','IBIL0','ret'])):
        add('H04','贫血伴 LDH、IBIL、RET% 均高于本地上限，已确认 RET# 升高。复核结合珠蛋白及血涂片，当前组合不能确诊溶血。','多项结果提示需要检查红细胞是否破坏过快，尚不能确定贫血原因。')
    counts_ok=all(d.get(k,0)<=d.get('wbc',float('inf')) for k,_,_ in DIFF)
    if counts_ok and 'W01' in checked and 'neu' in d and 1.5<=(low('neu') or 0)<=1.8:
        x=d['neu']
        if x<low('neu'):
            grade='重度' if x<.5 else '中度' if x<1 else '轻度'
            add('W01',f"ANC {x:g} ×10⁹/L，低于本地下限 {low('neu'):g}，{grade}中性粒细胞减少。单次不能判断病因和持续时间。",f"中性粒细胞{grade}减少。请及时联系医生，若有发热请立即就医。",severity=grade)
    if counts_ok and 'W02' in checked and d.get('eos',0)>.5:
        x=d['eos']
        grade='重度' if x>5 else '中度' if x>=1.5 else '轻度'
        add('W02',f'EO# {x:g} ×10⁹/L，{grade}嗜酸性粒细胞增多。结合病史及持续时间评估。',f'嗜酸性粒细胞{grade}增多，单次结果无法确定原因。',severity=grade)
    if 'L03' in checked and bili_ok and d.get('tbil',0)>0 and 0<d.get('ALB0',0)<d.get('tp',float('inf')):
        s=.66*log10(d['tbil'])-.085*d['ALB0']
        g=1 if s<=-2.60 else 2 if s<=-1.39 else 3
        add('L03',f"ALBI = 0.66 × log₁₀({d['tbil']:g}) − 0.085 × {d['ALB0']:g} = {s:.4f}，Grade {g}。按未舍入值分级（≤ −2.60、≤ −1.39、其余）。",f'根据白蛋白和总胆红素估算，肝功能为 ALBI {g} 级（共三级，级数越高表示肝功能越差）。这不能判断肿瘤分期或个人生存时间。')
    if 'N01' in checked:
        hits=[f"{name} {d[k]:g} < {low(k):g}" for k,name in [('pot','K'),('phos','P'),('mg','Mg')] if 0<d.get(k,0)<(low(k) or 0)]
        if hits:
            add('N01','、'.join(hits)+' mmol/L。喂养前低于本地下限，符合再喂养问题高风险标准之一，需营养团队评估。','开始营养支持前已有电解质偏低，恢复进食时出现问题的风险较高，请由医生评估。')
    if 'D03' in checked:
        hits=[f"{name} {d[k]:g} ≥ {cut} {unit}" for k,name,cut,unit in [('apob','ApoB',1.3,'g/L'),('hscrp','hs-CRP',2.0,'mg/L')] if d.get(k,0)>=cut]
        if hits:
            add('D03','、'.join(hits)+'。符合风险增强因素，需结合基线风险评估，不自动升档。','在医生已评估的心血管风险基础上，部分指标提示需进一步评估。无法由此算出个人发病概率。')
    if 'E02' in checked and all(d.get(k,0)>0 for k in ('na','glu','urea')):
        x=sum(Decimal(str(d[k])) for k in ('na','na','glu','urea'))
        flag='达到' if x>=320 else '未达'
        add('E02',f'估算渗透压 = 2 × Na + GLU + Urea = {x:g} mOsm/kg，{flag} 320 切点。需结合容量状态、酮体及酸碱结果，无法单独确诊或排除 HHS。',f'估算的血液渗透压{flag}高渗评估切点。疑似高血糖高渗状态需要立即就医，不能等待本报告判断。')
