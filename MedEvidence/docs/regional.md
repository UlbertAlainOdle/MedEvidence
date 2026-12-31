# 地区研究扩展与适用性（科研原型）

仅核对已锁定的研究公式或指南筛查标准，未做本地临床校准、前瞻性试验或治疗效用验证。不要将生活地区等同于族裔，也不以强制计算补足证据缺口。各模型的结局不一样，不比较或平均概率，不套用另一模型的治疗分层。IFX 模型、阈值和现有参考范围规则不变。

## 风险计算：有来源的地区校准

- **欧洲 SCORE2** [[原文](https://doi.org/10.1093/eurheartj/ehab309)]：40–69 岁无既往 CVD 或糖尿病的表面健康成人。45 个队列推导 n=677684；25 个队列外部验证 n=1133181。外部 C-index 0.67–0.81。由年龄、性别、当前吸烟、SBP、TC、HDL-C（mmol/L）估计 10 年心血管死亡、非致死心肌梗死或卒中。[[作者公开四位小数系数表](https://api.repository.cam.ac.uk/server/api/core/bitstreams/30e76d7d-7bd4-442b-b6cb-d4ae08a8cc74/content)] Table 1；[[2021 ESC 国家分组](https://academic.oup.com/eurheartj/article/42/34/3227/6358713)] Fig.3。只匹配表中具名地区，排除 CKD、FH 等已知高危病况；本工具保守要求尚未接受降脂治疗、不在妊娠期。
- **SCORE2 Asia-Pacific** [[原文](https://doi.org/10.1093/eurheartj/ehae609)]：独立地区重校准（不是把欧洲模型直接套用在亚洲）。外部验证合并 C-index 0.710 (95% CI 0.677–0.744)；[[补充材料](https://api.repository.cam.ac.uk/server/api/core/bitstreams/1fddf9e9-94a6-446c-8c81-bf714d3e864b/content)] Table 4 为国家分组、Table 5 为再校准参数。中国大陆为高风险校准组，日本和香港为低风险校准组；包括表中其他国家。地区风险分组不是个人风险高低。国家级校准不意味着本医院或个体具有同样准确性。40–69 岁无 CVD 和糖尿病，其他限制同上。中国-PAR 原始公式未完整核验，本版并非中国-PAR。
- 计算：LP 为经中心化和缩放的风险因素乘回归系数之和（包含年龄交互）；P0=1−S0^exp(LP)，P=1−exp(−exp(scale1+scale2·ln(−ln(1−P0))))。参数固定在 research/regional.py，欧洲和亚太不得混用。单元测试用两篇原文中指定的示例近似核对。
- **美国 Framingham** [[2008 原始发表](https://pubmed.ncbi.nlm.nih.gov/18212285/)]：沿用既有已锁定公式，30–74 岁首次总 CVD、包括 TIA、心衰和外周动脉病，范围大于 SCORE2。美国 PREVENT 不冒充已接入。[[官方公式](https://www.framinghamheartstudy.org/fhs-for-researchers/fhs-risk-functions/cardiovascular-disease-10-year-risk/)]。
- **日本久山町（可选）** [[原始研究](https://doi.org/10.5551/jat.61960)] Supplement Table 3、[[勘误](https://www.jstage.jst.go.jp/article/jat/30/12/30_ER61960/_html/-char/en)]：原始简化积分法，40–84 岁既往无冠心病或卒中；10 年首次冠心病或动脉粥样硬化性脑梗死。原始简化模型 C-index 0.789（0.762–0.817），仅内部验证。年龄、性别、SBP、糖尿病、HDL、LDL、尿试纸蛋白尿（≥1+）、当前吸烟（每日规律 ≥1 支）、规律运动（每周至少3次休闲体育活动）全部须核实；原队列仅隔夜空腹者，LDL 由 Friedewald 公式估算，需确认检验口径相容；P=1−0.9696^exp(0.144·总分−2.4767)。此为原始模型而非后续 JAS 改版筛查分数。不能用 UACR 自动推断尿试纸阳性。

## 代谢综合征

- **CDS 2024** [[来源](https://cs.medjournals.cn/cn/zhtnbzz/toc/65062)]：腰围男90/女85 cm；空腹血糖≥6.1 或 OGTT 2h≥7.8 mmol/L 或已治疗糖尿病；血压≥130/85 或已治疗高血压；空腹 TG≥1.70；HDL<1.04 mmol/L。至少3项。OGTT 不详时保留血糖未知项目，不在结果可能翻转时判阴性。
- **JAS 2022** [[Table 3](https://pmc.ncbi.nlm.nih.gov/articles/PMC11150976/)]：脐部腰围男≥85、女≥90 cm 必须满足，并满足三组中的2组：TG≥150 mg/dL 或 HDL<40 mg/dL 或针对其中异常的治疗（只计一组）；SBP≥130 或 DBP≥85 或相应治疗；空腹血糖≥110 mg/dL 或已治疗糖尿病。不能把脂质拆成2个条件。
- **2009 六学会联合声明** [[Tables 1–2](https://doi.org/10.1161/CIRCULATIONAHA.109.192644)]：任意3/5项；腰围标准需明确选择 US 102/88、IDF Europid 94/80、IDF Asian 90/80（cm），不凭居住地推断族裔或覆盖欧洲/Japan各自不同标准；TG≥1.7、HDL男<1.0 女<1.3 mmol/L，TG或HDL各自相关药物治疗也计该项；BP≥130/85或相关治疗；FPG≥100 mg/dL 或已治疗高血糖。以联合声明列出的 SI 血脂口径为准，血糖按 mg/dL 口径。
- 都要求医生核实非孕成人、同批空腹血脂/血糖、腰围、血压和治疗状态，不直接诊断。对未经核实的状态不按“否”处理。

## 血脂

- **中国 2023 低危一级预防** [[表4](https://pmc.ncbi.nlm.nih.gov/articles/PMC10568545/)] TC 5.2/6.2，LDL 3.4/4.1，TG 1.7/2.3，non-HDL 4.1/4.9（mmol/L 的边缘升高/升高），HDL<1.0。要求成人空腹、医生确认 ASCVD 低危一级预防。
- **日本 JAS 2022** [[表1](https://pmc.ncbi.nlm.nih.gov/articles/PMC11150976/)] LDL 120/140、non-HDL 150/170、HDL<40、TG 空腹≥150 或非空腹≥175 mg/dL。空腹超过10小时。非空腹或 TG≥400 时不能按 Friedewald LDL；极高 TG 时直接 LDL（≥1000）和 non-HDL（≥600）也需核实。本模块不由数值重算 LDL。
- **欧洲 EAS/EFLM 2016** [[表5](https://doi.org/10.1093/eurheartj/ehw152)]：实验室标记切点（非 ESC/EAS 治疗目标）。TC≥5、LDL≥3、HDL≤1、TG 空腹≥1.7/非空腹≥2、non-HDL 空腹≥3.8/非空腹≥3.9 mmol/L。
- **美国 NIH 成人一般参考浓度** [[NHLBI](https://www.nhlbi.nih.gov/health/blood-cholesterol/diagnosis)]、[[MedlinePlus](https://medlineplus.gov/cholesterollevelswhatyouneedtoknow.html)]：年龄≥20，TC<200、LDL<100、non-HDL<130 mg/dL 为一般参考；HDL 男<40、女<50 偏低。空腹 TG 150/200/500 mg/dL 分界源自 [[NCEP ATP III concentration categories](https://www.nhlbi.nih.gov/files/docs/resources/heart/atp-3-cholesterol-full-report.pdf)] 表II.3–1；仅使用浓度分类，不采用过时治疗目标。美国 ACC/AHA 2026 风险分层治疗目标并非本功能。

应用中化验统一用 mmol/L；原文 mg/dL 阈值采用原始未舍入数值换算（胆固醇 ×38.67、TG ×88.57、血糖 ×18.018）。原文直接给出 mmol/L 阈值则使用其本身。精确比较不先舍入。界面应说明单位与检测方法。不同地区实验室参考和风险阈值有实际差异，不隐藏，也不能作为准确率差异的依据。

## 常规血常规下限

沿用 W01 的本地实验室下限输入（1.5–1.8 ×10⁹/L）及医生核对，不能凭国籍选 ANC 下限。其他血常规项目由本次原单参考范围给出；无适用区间显示未判断。EHA 指南区分年龄、检验背景和可能的人群差异：[[2023 EHA Guidelines](https://pmc.ncbi.nlm.nih.gov/articles/PMC10065839/)]。未来接入经验证的机构参考区间配置，保留人群及分析方法版本，不能自动猜测个人适用范围。

## 接口

`evaluate(data,units,confirmed)` 接收已按标准单位规范化的输入，返回可序列化的每类记录。原 `homeRegion` 用作候选地区，但需单独确认该研究标准适用。三类 gate 为 regionalCvd, regionalMets, regionalLipids，附加 regionalHisayama（日本可选）。确认时为 yes；不确认不能执行。字段见 regional.py GATES/LABELS。tgRx/hdlRx 是针对对应异常的治疗，不能从任意调脂用药推断。lipidFasting 是本次样本按对应标准的空腹状态，ldlMethod 为 direct/calculated。waistStandard 只在联合声明中用，必须明确选择；proteinuria（已核实尿试纸 ≥1+）及 exercise（规律运动）用于原始久山町评分。未知历史或单位不可默认填充。missing / pending / invalid / ineligible / unsupported / partial / ok 状态均有解释，结果不等于校准或临床验证成功。原有模块独立保留，避免同次报告内混用不相同终点或同类地区规则。

测试：`python -B -m unittest research.test_regional`（合成场景与已发表例子，不接触原始患者数据）。

## 尚未完成

未接入中国-PAR、PREVENT、SCORE2-OP、SCORE2-Diabetes 等模型；未为每个地区验证血脂或 CBC 参考区间。对缺口明确标注不支持和原因，不用邻国模型或统一人群数据库假装已覆盖。下一步核验完整系数、单位、适用门槛、独立样例及本地验证。
