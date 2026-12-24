"""Export coverage from actual dependencies. No patient files."""
from pathlib import Path
from collections import Counter
import sys,csv
base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base))
import app
from research.combined import catalog

extra=[
 ('wbc neu eos bas neup lymp monp eosp basp','分类计数与总数一致性，需区分绝对值及百分比'),
 ('rbc hct mch mchc rdw rdwsd ret','贫血形态补充，需仪器参考区间和网织红细胞背景'),
 ('mpv pdw pltcrit','血小板参数依赖仪器，不独立推断血栓风险'),
 ('tbil tp glob pa ldh','蛋白与胆红素组合需核实标本，不从单项推断肝病或营养状态'),
 ('urea na pot cl mg phos co2','研究电解质与酸碱平衡前先确认标本、TCO₂ 口径和本地阈值'),
 ('apoa apob','待核对风险分层和治疗背景，不套用普遍控制目标'),
 ('fol trf','需结合检测方法、补充史和炎症背景'),
 ('inr fib tt','需结合抗凝药、检验方法和采样条件'),
 ('hscrp pct','需明确心血管风险或感染场景，不与常规 CRP、血小板压积混用')]
why={k:v for keys,v in extra for k in keys.split()}
primary={'IFX':app.p.RAW_FEATURES[1:],'H01':['HB0'],'K01':['Cr0'],'L01':['ast','alt','PLT0']}
primary.update({r['id']:r['keys'] for r in catalog()})
qc={k:'WBC 与分类绝对计数和百分比交叉核对' for k in 'wbc neu Lyn0 M0 eos bas neup lymp monp eosp basp'.split()}
qc.update({k:'红细胞指数交叉核对' for k in 'HB0 rbc hct mcv mch mchc'.split()})
counts=Counter()
with (base/'docs/coverage.csv').open('w',newline='',encoding='utf-8-sig') as out:
    w=csv.writer(out)
    w.writerow(['字段','中文名','标准单位','已接入的专项或规则','当前用途与研究边界'])
    for k in app.labs:
        codes=[c for c,keys in primary.items() if k in keys]
        counts[bool(codes)]+=1
        w.writerow([k,app.names[k],app.fields[k]['unit_or_codes'],' | '.join(codes) or ('交叉核对' if k in qc else '仅参考区间'),
                    qc.get(k,'')+('。' if k in qc else '')+('具体适用条件见规则卡，未审核' if codes else why[k])])
print(counts)
with (base/'docs/combined.md').open('w',encoding='utf8') as f:
    f.write('# 扩展研究登记 · v0.10.0\n\n[71 项覆盖表](coverage.csv) · [计算与条件](../research/combined.py) · [新增分析及质控](../research/extended.py) · [心肾代谢说明](cardiorenal.md) · [慢乙肝模型](../research/hepatitis.py) · [边界测试](../research/test_combined.py)\n\n')
    f.write('仅供科研。以下均为候选规则，未经过独立临床发布审核。不自建综合分数，不合并论文，不把表型或指南切点换算为个体概率。\n\n')
    for r in catalog():
        f.write("### "+r['id']+"　"+r['title']+"\n\n["+r['source']+"]("+r['url']+")\n\n")
        f.write('同批指标 '+(' 或 ' if r['any_input'] else '、').join(r['keys'])+('，另需年龄、性别和 '+'、'.join(r['extra']) if r['extra'] else '')+'。'+(r['gate'] or '满足输入条件后自动核对')+'。\n\n')
