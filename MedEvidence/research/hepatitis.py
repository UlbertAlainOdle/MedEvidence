"""Cohort-specific scores, computed from normalized laboratory units."""
from decimal import Decimal as D

RULES={
 'L04':('aMAP · 肝细胞癌风险分层','ALB0 tbil PLT0','Fan 等 · J Hepatol 2020 · PMID 32707225','https://pubmed.ncbi.nlm.nih.gov/32707225/','成人慢性乙肝，开始抗病毒治疗时的同次基线数据，无肝癌史，已核实年龄、性别及胆红素、白蛋白与血小板的干扰因素'),
 'L05':('APRI · 肝纤维化评估','ast PLT0','WHO 2024 · 慢性乙肝指南 · 无创分期','https://www.ncbi.nlm.nih.gov/sites/books/NBK614988/','成人慢性乙肝，抗病毒治疗前稳定期，已核实 AST 本地参考上限，排除急性肝炎及非肝源性 AST 升高或血小板减少')
}
GRADES={'L04':'B','L05':'A'}

def amap_band(x):
    if not 0<=x<=100: return None
    return '低' if x<50 else '高' if x>60 else '中'

def display(x,cuts):
    rounded=round(x,2)
    for c in cuts:
        if rounded==c and x!=c:
            return ('略低于' if x<c else '略高于')+str(c)
    return f'{x:.2f}'

def assess(d,ranges,checked,add):
    if d.get('age',0)<18 or d.get('PLT0',0)<=0: return
    def num(k): return D(str(d[k]))
    plt=num('PLT0')
    if ('L04' in checked and d.get('sex') in ('F','M') and
        0<d.get('ALB0',0)<d.get('tp',float('inf')) and
        d.get('tbil',0)>0 and max(d.get('DBIL0',0),d.get('IBIL0',0))<=d['tbil']):
        sex=int(d['sex']=='M')
        albi=D('.66')*num('tbil').log10()-D('.085')*num('ALB0')
        score=(D('.06')*num('age')+D('.89')*sex+D('.48')*albi-D('.01')*plt+D('7.4'))*100/D('14.77')
        band=amap_band(score)
        if band:
            value=display(score,[50,60])
            add('L04',f'年龄越大、TBIL 越高，分值越高。男性编码为 1，女性为 0。ALB 和 PLT 越高，分值越低。按原值分组，低于 50 为低，50 至 60 为中，超过 60 为高。原研究随访 3 或 5 年，分数不能解读为个人发病概率。',
                f'根据年龄、性别、白蛋白、总胆红素和血小板，您在研究中对应未来发生肝癌的{band}风险组。分组不能判断现在是否患癌，也不能算出您个人的发病概率。请和医生讨论定期检查安排。',
                value=value,band=band+'风险组',metric='aMAP',context='慢性乙肝 · 治疗基线',
                formula=f"[0.06 × Age({d['age']}) + 0.89 × Sex({sex}) + 0.48 × (0.66 × log₁₀(TBIL {num('tbil')}) − 0.085 × ALB {d['ALB0']:g}) − 0.01 × PLT {plt} + 7.4] × 100 / 14.77")
    hi=ranges.get('ast',[None,None])[1]
    if 'L05' in checked and d.get('ast',0)>0 and hi and hi>0:
        x=100*num('ast')/(D(str(hi))*plt)
        value=display(x,[D('0.5'),1])
        band='超过肝硬化切点' if x>1 else '超过显著纤维化切点' if x>D('.5') else '未超过筛查切点'
        add('L05',f'AST 相对上限越高、PLT 越低，指数越高。WHO 慢性乙肝路径以 >0.5 提示显著纤维化（≥F2），>1.0 提示肝硬化（F4）。需结合临床及弹性成像，单项不能确诊或排除。',
            ('这次肝酶和血小板的组合提示需要进一步评估肝脏是否有明显瘢痕。' if x>D('.5') else '这次肝酶和血小板的组合未超过筛查界限，仍不能排除肝脏纤维化。')+'请结合医生检查和肝脏弹性检测判断。',
            value=value,band=band,metric='APRI',context='慢性乙肝 · 治疗前',
            formula=f"(AST {num('ast')} / 本地上限 {hi}) × 100 / PLT {plt}")
