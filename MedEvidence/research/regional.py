"""Regional research-only screening, never a diagnosis or treatment recommendation.

All values passed to evaluate are already normalized by the server. Labs used
here are in mmol/L; non-lab fields have explicit listed units. No demographics
are inferred from residence. See docs/regional.md for derivation and gates.
"""
from math import exp, expm1, log, isfinite
from decimal import Decimal

SCORE2_URL = "https://doi.org/10.1093/eurheartj/ehab309"
SCORE2_PARAMS = "https://api.repository.cam.ac.uk/server/api/core/bitstreams/30e76d7d-7bd4-442b-b6cb-d4ae08a8cc74/content"
ASIA_URL = "https://doi.org/10.1093/eurheartj/ehae609"
ASIA_PARAMS = "https://api.repository.cam.ac.uk/server/api/core/bitstreams/1fddf9e9-94a6-446c-8c81-bf714d3e864b/content"
ESC_GUIDE = "https://academic.oup.com/eurheartj/article/42/34/3227/6358713"
JAS = "https://pmc.ncbi.nlm.nih.gov/articles/PMC11150976/"
HISAYAMA = "https://doi.org/10.5551/jat.61960"
HIS_ERRATUM = "https://www.jstage.jst.go.jp/article/jat/30/12/30_ER61960/_html/-char/en"
CDS = "https://cs.medjournals.cn/cn/zhtnbzz/toc/65062"
CN_LIPID = "https://pmc.ncbi.nlm.nih.gov/articles/PMC10568545/"
JOINT = "https://doi.org/10.1161/CIRCULATIONAHA.109.192644"
EAS_LIPID = "https://doi.org/10.1093/eurheartj/ehw152"
US_LIPID = "https://www.nhlbi.nih.gov/health/blood-cholesterol/diagnosis"
US_TG = "https://www.nhlbi.nih.gov/files/docs/resources/heart/atp-3-cholesterol-full-report.pdf"
US_LEVELS = "https://medlineplus.gov/cholesterollevelswhatyouneedtoknow.html"
FRAM = "https://www.framinghamheartstudy.org/fhs-for-researchers/fhs-risk-functions/cardiovascular-disease-10-year-risk/"

CN = set("cn cn_n cn_ne cn_e cn_c cn_s cn_sw cn_nw js".split())
# ESC 2021 Figure 3: named countries only. These are not inferred by continent.
EU_GROUPS = (
    "be dk fr il lu no es ch nl gb",
    "at cy fi de gr is ie it mt pt sm si se",
    "al ba hr cz ee hu kz pl sk tr",
    "dz am az by bg eg ge kg lv lb ly lt me ma md ro ru rs sy mk tn ua uz",
)
# SCORE2 Asia-Pacific supplementary Tables 4/5. Countries not listed there
# stay unresolved. Syria is listed by both: retain original 2021 ESC version.
AP_GROUPS = (
    "hk kr jp au nz sg",
    "th lk",
    "kw mv to np jo bt bn cn my in bd ir bh ae vn kh",
    "kp tl qa mm sa pg la id as ph pk iq fj tm om ye mn af sb ki fm vu tj",
)
GROUPS = ("低", "中", "高", "极高")
EU = {c: i for i, group in enumerate(EU_GROUPS) for c in group.split()}
AP = {c: i for i, group in enumerate(AP_GROUPS) for c in group.split()}
# Only actual European countries use the European-origin waist and EAS lab
# profile suggestions; ESC calibrated risk includes additional states.
EU_LABS = set("be dk fr lu no es ch nl gb at fi de gr is ie it mt pt sm si se al ba hr cz ee hu pl sk by bg lv lt me md ro ru rs mk ua".split())

COEFS = {
    "M": (0.3742, 0.6012, 0.2777, 0.1458, -0.2698,
          -0.0755, -0.0255, -0.0281, 0.0426, 0.9605),
    "F": (0.4648, 0.7744, 0.3131, 0.1002, -0.2606,
          -0.1088, -0.0277, -0.0226, 0.0613, 0.9776),
}
EU_SCALE = (
    (-0.5699, 0.7476, -0.7380, 0.7019),
    (-0.1565, 0.8009, -0.3143, 0.7701),
    (0.3207, 0.9360, 0.5710, 0.9369),
    (0.5836, 0.8294, 0.9412, 0.8329),
)
AP_SCALE = (
    (-0.375229965, 0.62020875, -0.986572446, 0.536743779),
    (0.284885676, 0.778128607, 0.08278687, 0.718980326),
    (0.778231091, 0.844985356, 0.611474287, 0.703624072),
    (0.608975204, 0.679014197, 0.502751798, 0.555577072),
)
YESNO = {"yes", "no"}
WAIST = {"us": (102, 88), "europid": (94, 80), "asian": (90, 80)}
NATIVE = {"tc", "hdl", "ldl", "tg", "glu"}
BOUNDS = {"age": (18, 120), "tc": (1, 15), "hdl": (0.2, 5),
          "ldl": (0.05, 15), "tg": (0.05, 50), "glu": (0.1, 70),
          "sbp": (50, 280), "dbp": (25, 180), "waist": (35, 250),
          "ogtt": (0.1, 70)}
ENUM = {"sex": {"M", "F"}, "bpRx": YESNO, "smoke": YESNO,
        "dm": {"no", "treated", "untreated"}, "tgRx": YESNO,
        "hdlRx": YESNO, "proteinuria": YESNO, "exercise": YESNO,
        "lipidFasting": YESNO, "ldlMethod": {"direct", "calculated"},
        "waistStandard": set(WAIST)}
GATES = {
    "regionalCvd": "医生确认首次事件一级预防、未妊娠、病情稳定且所选地区适用；美国版须 30–74 岁。SCORE2/亚太版另需无糖尿病、CKD、家族性高胆固醇血症或其他高危遗传性脂质/血压疾病，未接受降脂治疗。",
    "regionalHisayama": "医生确认适用日本久山町原始研究：40–84 岁、无既往冠心病或卒中，隔夜空腹，LDL 与 Friedewald 估值口径相容；血压、糖尿病状态、当前每日规律吸烟 ≥1 支、尿试纸蛋白尿 ≥1+、每周休闲体育运动至少 3 次等均已核实。",
    "regionalMets": "医生确认适用成人非孕标准；同次规范空腹血糖及血脂、腰围与静息血压、相关病史及药物治疗状态已核实；腰围标准由用户按人群适用性确认（不推断族裔）。日本腰围在脐部测量。",
    "regionalLipids": "医生确认成人脂质检验口径、空腹状态和 LDL 检测方法适用；日本版空腹指 >10 小时；中国版另需确认 ASCVD 一级预防低危人群。这里只进行筛查或参考浓度标记，不输出治疗目标。",
}
LABELS = {"sex": "性别", "age": "年龄", "tc": "总胆固醇", "hdl": "HDL-C",
          "ldl": "LDL-C", "tg": "甘油三酯", "glu": "空腹血糖", "ogtt": "OGTT 2h",
          "sbp": "收缩压", "dbp": "舒张压", "waist": "腰围", "bpRx": "降压治疗",
          "smoke": "当前吸烟", "dm": "糖尿病状态", "tgRx": "高 TG 治疗",
          "hdlRx": "低 HDL 治疗", "proteinuria": "尿蛋白试纸 ≥1+",
          "exercise": "休闲体育运动 ≥3 次/周", "lipidFasting": "空腹状态", "ldlMethod": "LDL 测定方法",
          "waistStandard": "确认的腰围标准"}

def dnum(x):
    return Decimal(str(x))

def chol(x):
    return dnum(x) * Decimal("38.67")

def trig(x):
    return dnum(x) * Decimal("88.57")

def glucose(x):
    return dnum(x) * Decimal("18.018")

def score2(age, sex, smoker, sbp, tc, hdl, tier, asia=False):
    """Exact published four-decimal core and region-specific scaling.
    Only works for intended 40–69, DM-negative population (gate outside).
    """
    a, s, p, t, h = (age-60)/5, int(smoker), (sbp-120)/20, tc-6, (hdl-1.3)/.5
    vals = (a,s,p,t,h,a*s,a*p,a*t,a*h)
    b = COEFS[sex]
    lp = sum(x*y for x,y in zip(vals,b[:-1]))
    scales = (AP_SCALE if asia else EU_SCALE)[tier]
    intercept,slope = scales[:2] if sex == "M" else scales[2:]
    # log(-log(1-p_uncal)) = log(-log(S0)) + LP, without cancellation.
    r = -expm1(-exp(intercept + slope*(log(-log(b[-1])) + lp)))
    return r

def hisayama(d):
    agepts = (0,5,11,16,20)[min((d["age"]-40)//10,4)]
    sbp = d["sbp"]
    h,l = chol(d["hdl"]),chol(d["ldl"])
    pts = {
        "年龄": agepts, "男性": 7 if d["sex"] == "M" else 0,
        "收缩压": sum(sbp>=v for v in (120,130,140,160)),
        "糖尿病": 3 if d["dm"] != "no" else 0,
        "HDL-C": 0 if h>=60 else 1 if h>=40 else 2,
        "LDL-C": sum(l>=v for v in (120,140,160)),
        "蛋白尿": 4 if d["proteinuria"] == "yes" else 0,
        "吸烟": 2 if d["smoke"] == "yes" else 0,
        "无规律运动": 2 if d["exercise"] == "no" else 0,
    }
    p = -expm1(log(.9696)*exp(.144*sum(pts.values())-2.4767))
    return p, pts

def country(d):
    c = d.get("homeRegion")
    if not isinstance(c,str): return None
    return "cn" if c in CN else c

def result(id, title, source, url, region, required, gate, endpoint, links=None):
    return dict(id=id,title=title,source=source,url=url,region=region,
                required=required,conditions=GATES[gate],endpoint=endpoint,
                links=links or [],missing=[],values={},status="pending",summary="需确认适用条件。")

def ready(r,d,units,confirmed,gate):
    if not confirmed or d.get(gate) != "yes":
        return False
    missing = []
    invalid = []
    for k in r["required"]:
        if k not in d or d[k] is None or d[k] == "":
            missing.append(k)
        elif k in BOUNDS:
            v = d[k]
            lo,hi = BOUNDS[k]
            if type(v) not in (int,float) or not isfinite(v) or not lo<=v<=hi or (k=="age" and type(v) is not int):
                invalid.append(k)
            if k in NATIVE and units.get(k) != "mmol/L":
                invalid.append(k)
        elif k in ENUM and (not isinstance(d[k],str) or d[k] not in ENUM[k]):
            invalid.append(k)
    r["missing"] = missing
    if missing:
        r.update(status="missing",summary="缺少："+"、".join(LABELS.get(k,k) for k in missing))
    if invalid:
        r.update(status="invalid",summary="输入或单位需复核："+"、".join(LABELS.get(k,k) for k in dict.fromkeys(invalid)))
    if missing or invalid: return False
    if {"tc","hdl"}<=set(r["required"]) and d["hdl"]>=d["tc"]:
        r.update(status="invalid",summary="HDL-C 不低于 TC，请核对。")
        return False
    if {"tc","ldl","hdl"}<=set(r["required"]) and d["ldl"]>d["tc"]-d["hdl"]+0.05:
        r.update(status="invalid",summary="LDL-C 超出 non-HDL-C（允许 0.05 mmol/L 舍入差），请核对。")
        return False
    if {"sbp","dbp"}<=set(r["required"]) and d["dbp"]>=d["sbp"]:
        r.update(status="invalid",summary="舒张压不低于收缩压，请核对。")
        return False
    return True

def unsupported(id,title,c,gate):
    return dict(id=id,title=title,source="",url="",region=c or "未知",
                required=[],conditions=GATES[gate],endpoint="",links=[],missing=[],
                values={},status="unsupported",summary="此地区未接入可核验的适用版本；不借用其他地区的模型。")

def risk_result(r,p,**extras):
    r.update(status="ok",summary=f"10 年首次事件研究估算：{100*p:.2f}%。非本院验证，不能与不同终点的概率直接比较。",
             values={"risk":p,"risk_percent":100*p,**extras})
    return r

def cvd(d,units,confirmed,c):
    gate="regionalCvd"
    if c=="us":
        r=result("regional_cvd_us","美国 · Framingham 总 CVD","D’Agostino 等 Circulation 2008，血脂版",FRAM,c,
                 ["age","sex","tc","hdl","sbp","bpRx","smoke","dm"],gate,
                 "10 年首次总 CVD（冠心病、脑卒中/TIA、外周动脉病、心衰）")
        if ready(r,d,units,confirmed,gate):
            if not 30<=d["age"]<=74: r.update(status="ineligible",summary="Framingham 适用 30–74 岁。")
            else:
                from research.cardiorenal import framingham
                p,z,s=framingham(d["age"],d["sex"]=="M",float(chol(d["tc"])),float(chol(d["hdl"])),d["sbp"],d["bpRx"]=="yes",d["smoke"]=="yes",d["dm"]!="no")
                risk_result(r,p,linear_predictor=z,baseline_survival=s)
        return r
    if c not in EU and c not in AP:
        return unsupported("regional_cvd","地区心血管风险",c,gate)
    asia=c not in EU
    tier=(AP if asia else EU)[c]
    title=("SCORE2 亚太版" if asia else "SCORE2 欧洲版")+" · "+GROUPS[tier]+"风险地区校准"
    r=result("regional_cvd_ap" if asia else "regional_cvd_eu",title,
             "Hageman 等 Eur Heart J 2025，亚太版 Suppl Tables 4/5" if asia else "SCORE2 2021，更新补充材料 Table 1",
             ASIA_URL if asia else SCORE2_URL,c,["age","sex","tc","hdl","sbp","smoke","dm"],gate,
             "10 年首次致死/非致死 CVD（心血管死亡、非致死 MI 或卒中）",
             [SCORE2_PARAMS,ASIA_PARAMS] if asia else [SCORE2_PARAMS,ESC_GUIDE])
    if ready(r,d,units,confirmed,gate):
        if not 40<=d["age"]<=69 or d["dm"]!="no":
            r.update(status="ineligible",summary="当前 SCORE2 版本限 40–69 岁且无糖尿病；高龄/糖尿病专版未接入。")
        else:
            p=score2(d["age"],d["sex"],d["smoke"]=="yes",d["sbp"],d["tc"],d["hdl"],tier,asia)
            risk_result(r,p,calibration=GROUPS[tier],calibration_version="Asia-Pacific" if asia else "Europe")
    return r

def japanese_score(d,units,confirmed,c):
    gate="regionalHisayama"
    if c!="jp": return unsupported("regional_hisayama","日本久山町 ASCVD",c,gate)
    r=result("regional_hisayama","日本 · 久山町原始简化评分","Honda 等 J Atheroscler Thromb 2022，Suppl Table 3；2023 勘误",HISAYAMA,c,
             ["age","sex","sbp","dm","hdl","ldl","proteinuria","smoke","exercise"],gate,
             "10 年首次冠心病或动脉粥样硬化性脑梗死",[HIS_ERRATUM])
    if ready(r,d,units,confirmed,gate):
        if not 40<=d["age"]<=84:
            r.update(status="ineligible",summary="此原始评分限 40–84 岁。")
        else:
            p,points=hisayama(d)
            risk_result(r,p,points=points,total_points=sum(points.values()))
            r["summary"]+=" 原文仅内部验证；不同于 JAS 指南修订版。"
    return r

def mets(d,units,confirmed,c):
    gate="regionalMets"
    common=["age","sex","waist","sbp","dbp","bpRx","glu","tg","hdl","dm"]
    if c=="cn":
        r=result("regional_mets_cn","中国 · 代谢综合征五项","CDS 2024，代谢综合征诊断标准",CDS,c,common,gate,"筛查标准核对（非确诊）")
    elif c=="jp":
        r=result("regional_mets_jp","日本 · 中心性肥胖 + 三类危险因素","JAS 2022 Table 3",JAS,c,common+["tgRx","hdlRx"],gate,"筛查标准核对（非确诊）")
    else:
        if c in {"us","ca"} or c in EU_LABS or c in AP or c in EU:
            r=result("regional_mets_joint","2009 联合声明 · 人群腰围标准","Alberti 等 Circulation 2009 Tables 1–2",JOINT,c,common+["tgRx","hdlRx","waistStandard"],gate,"筛查标准核对（非确诊）")
        else:
            # No restriction on location if user explicitly establishes one
            # supported population-specific criterion, never auto-assign.
            if not isinstance(d.get("waistStandard"),str) or d.get("waistStandard") not in WAIST:
                return unsupported("regional_mets","地区代谢综合征",c,gate)
            r=result("regional_mets_joint","2009 联合声明 · 人群腰围标准","Alberti 等 Circulation 2009 Tables 1–2",JOINT,c or "未知",common+["tgRx","hdlRx","waistStandard"],gate,"筛查标准核对（非确诊）")
    if not ready(r,d,units,confirmed,gate): return r
    male=d["sex"]=="M"
    bp=d["sbp"]>=130 or d["dbp"]>=85 or d["bpRx"]=="yes"
    if c=="cn":
        g=d["glu"]>=6.1 or d["dm"]=="treated"
        og=d.get("ogtt")
        if og is not None:
            if type(og) not in (int,float) or not isfinite(og) or not .1<=og<=70:
                r.update(status="invalid",summary="OGTT 2h 数值需核对。")
                return r
            g=g or og>=7.8
        elif not g: g=None
        checks={"腰围":d["waist"]>=(90 if male else 85),"血糖":g,"血压":bp,
                "TG":d["tg"]>=1.7,"HDL-C":d["hdl"]<1.04}
        met=sum(v is True for v in checks.values())
        unknown=sum(v is None for v in checks.values())
        positive=True if met>=3 else None if met+unknown>=3 else False
        threshold="五项中至少三项；血糖空腹 ≥6.1 或 OGTT 2h ≥7.8 或已治疗糖尿病"
    elif c=="jp":
        waist=d["waist"]>=(85 if male else 90)
        # Source thresholds expressed in mg/dL; compare before rounding.
        lip=trig(d["tg"])>=150 or chol(d["hdl"])<40 or d["tgRx"]=="yes" or d["hdlRx"]=="yes"
        gl=glucose(d["glu"])>=110 or d["dm"]=="treated"
        checks={"必要腰围":waist,"脂质（TG 或 HDL）":lip,"血压":bp,"血糖":gl}
        met=sum((lip,bp,gl)); positive=waist and met>=2
        threshold="腰围必达；三类危险因素中至少两类。脂质异常只计一类"
    else:
        w=WAIST[d["waistStandard"]][0 if male else 1]
        checks={"腰围":d["waist"]>=w,"血糖":glucose(d["glu"])>=100 or d["dm"]=="treated",
                "血压":bp,"TG":d["tg"]>=1.7 or d["tgRx"]=="yes",
                "HDL-C":d["hdl"]<(1.0 if male else 1.3) or d["hdlRx"]=="yes"}
        met=sum(checks.values()); positive=met>=3
        threshold=f"任意三项；用户确认腰围阈值 {w} cm；使用原声明 SI 脂质阈值"
    r.update(status="partial" if positive is None else "ok",
             summary=("达到" if positive else "待核实后才能判断是否达到" if positive is None else "未达到")+"所选版本筛查标准。"+threshold+"。不能据此确诊或排除疾病。",
             values={"criteria":checks,"met":met,"criterion_met":positive,"threshold":threshold})
    if positive is None: r["missing"]=["ogtt"]
    return r

def lipids(d,units,confirmed,c):
    gate="regionalLipids"
    common=["age","tc","hdl","ldl","tg","lipidFasting","ldlMethod"]
    if c=="cn":
        r=result("regional_lipid_cn","中国 · 低危一级预防参考分层","中国血脂管理指南 2023，表 4",CN_LIPID,c,common,gate,"血脂参考分层（非治疗目标）")
    elif c=="jp":
        r=result("regional_lipid_jp","日本 · 血脂异常筛查","JAS 2022 Table 1",JAS,c,common,gate,"血脂参考浓度标记（非治疗目标）")
    elif c in EU_LABS:
        r=result("regional_lipid_eu","欧洲 · 血脂实验室参考标记","EAS/EFLM 2016 联合声明 Table 5",EAS_LIPID,c,common,gate,"血脂参考浓度标记（非 ESC 风险治疗目标）")
    elif c=="us":
        r=result("regional_lipid_us","美国 · NHLBI 血脂参考与 TG 分类","NIH NHLBI/MedlinePlus 成人参考浓度；ATP III TG 分类",US_LIPID,c,common+["sex"],gate,"血脂参考浓度标记（非 ACC/AHA 2026 治疗目标）",[US_LEVELS,US_TG])
    else: return unsupported("regional_lipid","地区血脂参考",c,gate)
    if not ready(r,d,units,confirmed,gate): return r
    fasting=d["lipidFasting"]=="yes"
    tg=dnum(d["tg"]); nh=dnum(d["tc"])-dnum(d["hdl"])
    if c=="cn" and not fasting:
        r.update(status="ineligible",summary="中国低危参考分层需空腹样本。"); return r
    if c=="us" and d["age"]<20:
        r.update(status="ineligible",summary="此美国成人参考浓度适用于 20 岁及以上。"); return r
    if c=="us" and not fasting:
        r.update(status="ineligible",summary="美国分层组合限定空腹样本，以避免套用空腹 TG 分类。"); return r
    def high(x,a,b):
        return "升高" if x>=Decimal(str(b)) else "边缘升高" if x>=Decimal(str(a)) else "未达升高切点"
    if c=="cn":
        v={"TC":high(dnum(d["tc"]),5.2,6.2),"LDL-C":high(dnum(d["ldl"]),3.4,4.1),
           "HDL-C":"偏低" if dnum(d["hdl"])<1 else "未达降低切点",
           "TG":high(tg,1.7,2.3),"non-HDL-C":high(nh,4.1,4.9)}
    elif c=="jp":
        v={"LDL-C":high(chol(d["ldl"]),120,140),"HDL-C":"偏低" if chol(d["hdl"])<40 else "未达降低切点",
           "TG":"升高" if trig(d["tg"]) >= (150 if fasting else 175) else "未达升高切点",
           "non-HDL-C":high(chol(nh),150,170)}
    elif c in EU_LABS:
        def flag(value,limit):
            return "达到实验室异常标记切点" if value>=Decimal(str(limit)) else "未达标记切点"
        v={"TC":flag(dnum(d["tc"]),5),"LDL-C":flag(dnum(d["ldl"]),3),
           "HDL-C":"达到降低标记切点" if dnum(d["hdl"])<=1 else "未达标记切点",
           "TG":flag(tg,1.7 if fasting else 2),"non-HDL-C":flag(nh,3.8 if fasting else 3.9)}
    else:
        # Current NIH adult general reference concentrations, and ATP III TG
        # concentration categories only. Never use ATP III drug targets.
        t=trig(d["tg"]); hd=chol(d["hdl"]); non=chol(nh)
        v={"TC":"高于或等于参考切点" if chol(d["tc"])>=200 else "低于参考切点",
           "LDL-C":"高于或等于参考切点" if chol(d["ldl"])>=100 else "低于参考切点",
           "non-HDL-C":"高于或等于参考切点" if non>=130 else "低于参考切点",
           "HDL-C":"低于参考切点" if hd<(40 if d["sex"]=="M" else 50) else "达到参考切点",
           "TG":"极高" if t>=500 else "高" if t>=200 else "边缘升高" if t>=150 else "未达升高切点"}
    # Do not trust Friedewald-derived LDL with nonfasting or TG>=400. Also
    # suppress JAS specified unreliable direct LDL or non-HDL at extreme TG.
    uncertain=[]
    if "LDL-C" in v and (d["ldlMethod"]=="calculated" and (not fasting or trig(d["tg"])>=400) or trig(d["tg"])>=1000):
        v["LDL-C"]="检测口径需核实，暂不分层"; uncertain.append("LDL-C")
    if "non-HDL-C" in v and trig(d["tg"])>=600 and c=="jp":
        v["non-HDL-C"]="极高 TG 下需核实，暂不分层"; uncertain.append("non-HDL-C")
    r.update(status="partial" if uncertain else "ok",summary="；".join(k+"："+x for k,x in v.items())+"。参考浓度不等于个人治疗目标。",
             values={"labels":v,"non_hdl_mmol_l":float(nh),"fasting":fasting,"review":uncertain})
    return r

def evaluate(data,units,confirmed):
    """Return one record per core family; optional original Hisayama record.
    All status outputs are JSON-safe. No network, no storage, no IFX change.
    """
    if not isinstance(data,dict) or not isinstance(units,dict):
        raise ValueError("regional expects normalized data and unit mappings")
    c=country(data)
    out=[cvd(data,units,confirmed,c),mets(data,units,confirmed,c),lipids(data,units,confirmed,c)]
    if data.get("regionalHisayama")=="yes":
        out.append(japanese_score(data,units,confirmed,c))
    return out
