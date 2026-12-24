# IFX 公开数据筛查与真实病例压力测试

**未获得新的独立外部验证。** 下面是有真实内镜结果的探索性测试，不能替代论文第 52 周终点的外部验证。不用于临床评分、改阈值或重新训练。原预测服务保持不变。

## 检索与排除

[检索底稿](../research/public_search/)只含公开题录、文献片段及筛查工具，非系统综述。Europe PMC 检索题录含 infliximab、crohn* 和 mucosal healing / endoscopic remission / endoscopic healing 的开放附带补充材料文章，共 53 条。DataCite 按 infliximab 和 Crohn 相关词检索 dataset 类型返回 64 条，Dryad 查询 infliximab crohn 返回 2 条。各来源有版本重复或交叉，不能相加作为研究数。另核对开放网页和补充材料，未穷尽全部受控数据。底稿部分批量附件下载超时，改从 PMC 开放存档核对候选 Excel 文件。

|候选|本次判断|
|---|---|
|[Tang 等，BMC Gastroenterology 2022](https://link.springer.com/article/10.1186/s12876-022-02304-y)|可按 ID 合并治疗前资料、IFX 标记及 MH 标签。原内部中心，存在交叠，按下述方案仅做压力测试|
|[IFX 继发失应答后治疗研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC12481795/)|公开表涉及 IFX 优化或换药，不符合初次治疗起点|
|[儿童一线 IFX 试验](https://pmc.ncbi.nlm.nih.gov/articles/PMC8666701/)|52 周以 SES-CD <3 评估内镜缓解，不能直接对应无溃疡。原始数据需申请|
|[中山大学附属第一医院研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC12211268/)|第 30 周肠镜，数据需联系作者|
|[浙江中医药大学附属第一医院研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC9254140/)|可向作者申请，未核实逐例第 52 周无溃疡标签及完整基线字段，未对外发信|
|[ACCENT I](https://yoda.yale.edu/clinical-trial/nct00207662-accent-i-a-randomized-double-blind-placebo-controlled-trial-of-anti-tnfa-chimeric-monoclonal-antibody-infliximab-remicade-in-the-long-term-treatment-of-patients-with-moderately-to/)|受控数据，不能把公开试验汇总当作个体记录|

## 可复算的真实数据检查

从 MedEvidence 目录运行 python -B research/public_ifx_screen.py。脚本联网只请求 PMC 的三个固定公开附件，在内存读取。校验附件与本地模型、管线哈希，按编号一对一关联，不上传本地研究文件、不输出患者明细。只用主模型，0.57 为原分类阈值。没有拟合或选择新参数。

1. [公开附件 1–3](https://pmc.ncbi.nlm.nih.gov/articles/PMC9088028/#associated-data) 各 348 行，348 个唯一编号，IFX 和 MH 在附件 2 与 3 一致。附件 2 的治疗后血检未作为输入。124 例 IFX 标记为 1，123 例七项基线完整。来源为南京医科大学第一附属医院及苏州大学附属第二医院，2010–2021 年，与原论文内部中心和年份重叠。原研究以确诊时治疗前采血，未必紧邻首次 IFX，无法确认所有人既往未用生物制剂。复查为治疗后 10–14 个月，MH 包含无溃疡要求，没有逐例 52 周日期。
2. 附件 1 的 MO1、LY1、Plt1、Hb1、ESR 1、CRP1、Alb1 对应 M0、Lyn0、PLT0、HB0、ESR0、CRP0、ALB0。无明确肛周皮赘字段，普通 perianal 不能代替。另缺 GGT0、IBIL0、DBIL0、Ca0、Cr0、UA0。七个整列缺失均由冻结的开发集中位数填补，等同于大量输入固定，不能说明完整模型的可迁移性。
3. 与原 192 例逐对比较七项，统一数值到六位小数。最高匹配数为 7 的一条与留出集吻合，另两条为 6。主分析排除 ≥5 项相同者，共剔除 3 条。这是探索性筛查，可能错排或漏排，不能用作身份核验。仅排除 7 项全同者时 n=122，AUC 0.5658，准确率 54.1%。未根据预测结果挑病例。
4. 120 例中 MH 阳性 75 例。实际阳性中预测正确 41、漏判 34，实际阴性中预测正确 24、误判 21。灵敏度 54.7%，特异度 53.3%，准确率 54.2%，全预测阳性为 62.5%。平均预测概率 58.0%，Brier 0.2794。AUC 0.5659，病例级 bootstrap 2,000 次百分位 95% 区间 0.4491–0.6711，随机种子 20261224。区间未覆盖潜在重叠、缺列和终点差异造成的系统误差。

|对照|AUC|ACC|Brier|
|---|---:|---:|---:|
|原外部 60 例完整输入|0.8003|78.3%|0.1344|
|同一 60 例遮去同样七列|0.7324|75.0%|0.1640|
|公开 120 例，七列缺失|0.5659|54.2%|0.2794|

历史对照仅描述同批输入减少时的变化，不并入新样本。公开测试不支持将七项输入方式上线。下一步优先询问其他中心能否提供逐例 IFX 前原始字段、既往生物制剂史、第 52 周复查时点及无溃疡标签，并由数据提供方确认无患者重叠。先锁定纳排与预测，再核对结局。
