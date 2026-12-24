"""Research only. Additional clinical context is never inferred from blood tests."""
from research import population
from math import log, exp, expm1

RULES={
 'V01':('Framingham · 首次心血管事件','tc hdl','D’Agostino 等 · Circulation 2008 · 血脂版','https://www.framinghamheartstudy.org/fhs-for-researchers/fhs-risk-functions/cardiovascular-disease-10-year-risk/','30–74 岁，无既往心血管病，稳定期，已核实血压、吸烟、降压治疗及糖尿病史。美国模型，未在本地校准'),
 'K03':('肾功能与尿白蛋白分级','Cr0','NKF · GFR 与白蛋白尿分类','https://www.kidney.org/how-to-classify-ckd','已选肾功能专项，同期定量尿 UACR，已排除短暂性升高因素，单位为 mg/g'),
 'K04':('KFRE · 肾衰竭风险','Cr0','Tangri 等 · JAMA 2016 · 四变量地区校准版','https://doi.org/10.1001/jama.2015.18202','已确认长期肾病管理地区，成人已确诊稳定 CKD G3–G5，未透析、未移植，无急性肾损伤。已选肾功能专项，核实同期定量尿 UACR（mg/g）'),
 'G02':('代谢综合征 · 五项核对','glu tg hdl','中国糖尿病防治指南（2024版）· 代谢综合征','https://cs.medjournals.cn/cn/zhtnbzz/toc/65062','中国非孕成人，同次空腹静脉血浆 GLU 和血脂，腰围与静息血压已规范测量，病史及治疗情况已核实')
}
GRADES={'V01':'B','K03':'A','K04':'B','G02':'A'}
EXTRA={'V01':'sbp bpRx smoke dm','K03':'uacr','K04':'uacr','G02':'waist sbp dbp bpRx dm'}
BOUNDS={'sbp':(50,280),'dbp':(25,180),'waist':(35,250),'uacr':(.001,30000),'ogtt':(.1,70)}
ENUM={'bpRx':('yes','no'),'smoke':('yes','no'),'dm':('no','treated','untreated')}

def validate(d):
    population.validate(d)
    for k,(lo,hi) in BOUNDS.items():
        if k in d and (type(d[k]) not in (float,int) or not lo<=d[k]<=hi): raise ValueError
    for k,choices in ENUM.items():
        if k in d and d[k] not in choices: raise ValueError
    if 'dbp' in d and 'sbp' in d and d['dbp']>=d['sbp']: raise ValueError

def risk(s,z):
    return -expm1(log(s)*exp(z))

def pct(x):
    return '低于 0.1%' if x<.001 else '超过 99.9%' if x>.999 else f'{x:.1%}'

def framingham(age,male,tc,hdl,sbp,rx,smoker,dm):
    # Lipid inputs here are mg/dL.
    a,b,c,u,t,f,g,s,center=(
        (3.06117,1.12370,-.93263,1.93303,1.99881,.65451,.57367,.88936,23.9802)
        if male else (2.32888,1.20904,-.70833,2.76157,2.82263,.52873,.69154,.95012,26.1931))
    z=a*log(age)+b*log(tc)+c*log(hdl)+(t if rx else u)*log(sbp)+f*smoker+g*dm-center
    return risk(s,z),z,s

BASELINES={'北美':(.9751,.9240),'非北美':(.9832,.9365)}

def kfre(age,male,gfr,acr,version):
    z=-.2201*(age/10-7.036)+.2467*(male-.5642)-.5567*(gfr/5-7.222)+.4510*(log(acr)-5.137)
    s2,s5=BASELINES[version]
    return risk(s2,z),risk(s5,z),z

def assess(d,checked,primary,add):
    age=d.get('age',0)
    if age<18 or d.get('sex') not in ('M','F'):return
    male=d['sex']=='M'
    def ready(k):
        return k in checked and all(j in d for j in EXTRA[k].split()) and all(d.get(j,0)>0 for j in RULES[k][1].split())
    if ready('V01') and age>=30 and age<=74 and 1<=d['tc']<=15 and .2<=d['hdl']<=5 and d['hdl']<d['tc'] and d.get('ldl',0)<=d['tc']:
        rx=d['bpRx']=='yes'
        sm=d['smoke']=='yes'
        dm=d['dm']!='no'
        tc,hdl=d['tc']*38.67,d['hdl']*38.67
        p,z,s=framingham(age,male,tc,hdl,d['sbp'],rx,sm,dm)
        add('V01','终点包括冠心病、卒中、短暂性脑缺血发作、外周动脉病和心衰。年龄、TC 与 SBP 越高，估计风险越高，HDL-C 方向相反。美国队列，未做本地校准，不套用 ASCVD 分层或治疗阈值。',
            f'按美国研究估算，未来 10 年首次发生心血管问题的概率约为 {pct(p)}。计算考虑了年龄、性别、血压、血脂、吸烟和糖尿病情况。尚未在本地人群校准，请和医生一起解读。',
            metric='Framingham',value=pct(p),band='未来 10 年首次心血管事件风险',context='美国队列 · 未本地校准',plain='未来 10 年心血管风险',
            formula=f"{age} 岁 · {'男' if male else '女'} · TC / HDL-C {tc:.1f} / {hdl:.1f} mg/dL · SBP {d['sbp']} mmHg · 降压治疗 {int(rx)} · 当前吸烟 {int(sm)} · 糖尿病 {int(dm)}（1 为是）｜1 − {s} ^ exp({z:.5f})")
    if 'K' in primary and (ready('K03') or ready('K04')):
        gfr,_,code,_=primary['K']
        acr=d['uacr']
        ac,level=('A1','正常至轻度升高') if acr<30 else ('A2','中度升高') if acr<=300 else ('A3','重度升高')
        if ready('K03'):
            add('K03','按 eGFRcr 和 UACR 分列。单次结果不能确认慢性病程。',f'尿中白蛋白与肌酐的比值为 {acr:g} mg/g，属于{level}范围。需要结合以往尿检和肾功能结果判断。',
                metric='G / A',value=code+' · '+ac,band=level,context='尿白蛋白水平',plain='尿白蛋白水平',
                formula=f'UACR {acr:g} mg/g · A1 低于 30，A2 为 30–300，A3 高于 300')
        version=population.version_for(d.get('careRegion'))
        if ready('K04') and gfr<60 and version:
            s2,s5=BASELINES[version]
            two,five,z=kfre(age,male,gfr,acr,version)
            add('K04',f'终点为开始透析或接受肾移植。较低的 eGFRcr 和较高的 UACR 会推高估算。采用 CKD-EPI 2021 肌酐估值，{version}校准，未在本地验证。不能据此确定透析时点。',
                f'根据年龄、性别、肾脏过滤能力及尿白蛋白，估算未来 2 年内需要透析或肾移植的概率为 {pct(two)}，5 年内为 {pct(five)}。尚未在本地验证，不能预测具体时间。',
                metric='KFRE',value=f'2 年 {pct(two)} · 5 年 {pct(five)}',band='透析或肾移植',context=f'{version}版 · 未本地验证',plain='肾衰竭风险',
                formula=f"{age} 岁 · {'男' if male else '女'} · eGFRcr {gfr:.3f} · UACR {acr:g} mg/g ｜1 − S ^ exp({z:.5f})，S 为 {s2:.4f} / {s5:.4f}")
    if ready('G02') and d['hdl']<d.get('tc',float('inf')):
        glucose=d['glu']>=6.1 or d.get('ogtt',0)>=7.8 or d['dm']=='treated'
        unknown=not glucose and 'ogtt' not in d
        checks={'WC':d['waist']>=(90 if male else 85),'血糖':glucose,'血压':d['sbp']>=130 or d['dbp']>=85 or d['bpRx']=='yes','TG':d['tg']>=1.7,'HDL-C':d['hdl']<1.04}
        n=sum(checks.values())
        result='达到代谢综合征筛查标准' if n>=3 else '待核实血糖项' if unknown and n==2 else '未达到筛查标准'
        statuses='　'.join(k+(' ✓' if v else ' 待核实' if k=='血糖' and unknown else ' 未达') for k,v in checks.items())
        hit='、'.join(name for name,v in zip(['腰围','血糖','血压','甘油三酯','高密度脂蛋白胆固醇'],checks.values()) if v)
        note='未提供糖耐量试验 2 小时血糖，血糖项尚未完全评估。' if unknown else ''
        add('G02','五项中至少三项符合标准。腰围男 ≥90、女 ≥85 cm，GLU ≥6.1 或 OGTT 2h ≥7.8 或糖尿病已治疗，SBP ≥130 或 DBP ≥85 或高血压已治疗，TG ≥1.70，HDL-C 低于 1.04 mmol/L。'+note,
            f'五项中有 {n} 项符合代谢综合征的单项标准。'+('涉及'+hit+'。' if hit else '')+result+'。'+note+'请由医生结合病史确认。',
            metric='MetS',value=f'{n} / 5',band=result,context='已满足项目数',plain='代谢综合征筛查',formula=statuses)
