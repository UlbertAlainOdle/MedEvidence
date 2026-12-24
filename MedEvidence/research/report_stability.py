from pathlib import Path
import json

def render(path):
    rows=['# IFX 主模型重训稳定性回放','',
          '[预设方案](stability.md) · [汇总数据](stability-results.json) · [分析代码](../research/stability.py)','',
          '分类线附近的预测对重训更敏感。多变量偏离与翻转的相关方向在内外部不一致。相对分类线接近度，其他方法的错误识别 AUC 差值区间都跨过 0。没有足够依据把偏离、翻转或分类距离换算成患者可信度。','',
          '原样重拟合与冻结模型在两组评估病例上绝对差不超过 10⁻⁷。固定预处理与特征选择，仅重拟合分类器。逐例计算波动后汇总，格式为中位数 [第 25, 75 百分位]。','']
    names=dict(margin='接近 57% 分类线',knn='5 近邻偏离',mahal='收缩马氏偏离',sd='概率标准差',flip='分类翻转比例')
    def q(a):
        return f'{100*a[1]:.2f} [{100*a[0]:.2f}, {100*a[2]:.2f}]'
    def ci(a):
        return '{:.3f} [{:.3f}, {:.3f}]'.format(a['value'],*a['ci'])
    for label,r in json.loads(path.read_text(encoding='utf8')).items():
        rows.extend([f"## {label} · {r['n']} 人",'','|拟合方式|概率标准差（百分点）|5%–95% 宽度（百分点）|翻转比例（%）|','|---|---|---|---|',
                     f"|200 次分层重采样|{q(r['sd'])}|{q(r['width'])}|{q(r['flip'])}|",
                     f"|仅换 30 个种子|{q(r['seed_sd'])}|未统计|{q(r['seed_flip'])}|",''])
        for group,b in zip(['≤10','>10'],r['bands']):
            rows.append(f"- 距阈值 {group} 个百分点，共 {b['n']} 人，"+('翻转比例（%）为 '+q(b['flip']) if b['flip'] else '少于 5 人，不报告翻转比例')+'。')
        rows.extend(['','|排序依据|与标准差 ρ|与翻转 ρ|与平方误差 ρ|识别原分类错误 AUC|相对分类线接近度的 AUC 差|','|---|---|---|---|---|---|'])
        for k,v in r['methods'].items():
            rows.append('|{}|{:.3f}|{:.3f}|{}|{}|{}|'.format(names[k],v['sd'],v['flip'],ci(v['rho']),ci(v['auc']),ci(v['delta']) if k!='margin' else '参照'))
        rows.append('')
    rows.append('ρ 为 Spearman 相关。第二类表格中括号为评估病例重采样 2,000 次的 95% 区间，差值采用配对抽样。翻转相对原分类计算，重训波动不代表真实疗效区间。重复使用既有验证队列，不能当作独立确认。图 3C 分层未纳入本次稳定性实验。')
    path.with_suffix('.md').write_text('\n'.join(rows)+'\n',encoding='utf8')

if __name__=='__main__':
    render(Path(__file__).resolve().parents[1]/'docs/stability-results.json')
