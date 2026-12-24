# 扩展研究登记 · v0.10.0

[71 项覆盖表](coverage.csv) · [计算与条件](../research/combined.py) · [新增分析及质控](../research/extended.py) · [心肾代谢说明](cardiorenal.md) · [慢乙肝模型](../research/hepatitis.py) · [边界测试](../research/test_combined.py)

仅供科研。以下均为候选规则，未经过独立临床发布审核。不自建综合分数，不合并论文，不把表型或指南切点换算为个体概率。

### E01　阴离子间隙估算

[Mayo Clinic Laboratories · ELPSR，不计钾](https://www.mayocliniclabs.com/test-catalog/overview/113632)

同批指标 na、cl、co2。已核对同次血清生化，检验机构允许 TCO₂ 近似代替碳酸氢根，未混用血气数据。

### P01　球蛋白估算

[Clinical Methods · Serum Albumin and Globulin](https://www.ncbi.nlm.nih.gov/books/NBK204/)

同批指标 tp、ALB0。同次血清标本，非血浆总蛋白。

### P02　白蛋白与球蛋白比值

[MedlinePlus · A/G Ratio](https://medlineplus.gov/lab-tests/total-protein-and-albumin-globulin-a-g-ratio/)

同批指标 ALB0、glob。同次血清标本，GLB 来自检验报告，单位已核对。

### B01　总维生素 B12 初筛

[NICE NG239 · 表 1](https://www.nice.org.uk/guidance/ng239/chapter/Recommendations)

同批指标 b12。非孕成人，初筛总 B12，医生已核实本地检测切点适用，无近期补充或笑气等干扰。

### K02　联合估算肾小球滤过率

[CKD-EPI 2021 · Inker 等 NEJM，PMID 34554658](https://www.kidney.org/professionals/ckd-epi-creatinine-cystatin-equation-2021)

同批指标 Cr0、cys。已选肾功能专项，同次标准化 SCr、CysC，医生已确认适用。

### H02　贫血形态

[MSD 专业版 · 贫血评估](https://www.msdmanuals.com/professional/hematology/approach-to-the-patient-with-anemia/evaluation-of-anemia)

同批指标 HB0、mcv。满足输入条件后自动核对。

### T01　转铁蛋白饱和度计算

[Mayo Clinic Laboratories · SAT 2503](https://www.mayocliniclabs.com/test-catalog/Overview/2503)

同批指标 fe、tibc。满足输入条件后自动核对。

### I03　IBD 贫血与铁代谢

[ECCO 2024 · 贫血章节](https://doi.org/10.1093/ecco-jcc/jjad108)

同批指标 HB0、ferr、tsat。已选贫血专项，成人 IBD 患者，医生确认有炎症并核对近期补铁等干扰。

### D01　非高密度脂蛋白胆固醇

[中国血脂管理指南 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10568545/)

同批指标 tc、hdl。满足输入条件后自动核对。

### D02　低危人群血脂分层

[中国血脂管理指南 2023 · 表 4](https://pmc.ncbi.nlm.nih.gov/articles/PMC10568545/)

同批指标 tc、tg、hdl、ldl。中国成人，空腹采样，医生已确认属于 ASCVD 一级预防低危人群。

### G01　空腹血糖与糖化血红蛋白

[ADA 2026 · 表 2.1、2.2](https://doi.org/10.2337/dc26-S002)

同批指标 glu、a1c。非孕、未诊断糖尿病的成人，空腹至少 8 小时的静脉血浆 GLU，HbA1c 已标准化且无已知干扰。

### L02　疑似药物性肝损伤的生化模式

[AASLD 2023 · DILI 实践指导](https://pmc.ncbi.nlm.nih.gov/articles/PMC9936988/)

同批指标 alt、alp。医生确认疑似药物性肝损伤，基线肝酶正常，发病初次结果及对应上限已核实。

### C01　凝血时间组合提示

[ARUP Consult · 凝血时间延长评估](https://arupconsult.com/content/prolonged-clotting-time-evaluation)

同批指标 pt_sec、aptt。满足输入条件后自动核对。

### V01　Framingham · 首次心血管事件

[D’Agostino 等 · Circulation 2008 · 血脂版](https://www.framinghamheartstudy.org/fhs-for-researchers/fhs-risk-functions/cardiovascular-disease-10-year-risk/)

同批指标 tc、hdl，另需年龄、性别和 sbp、bpRx、smoke、dm。30–74 岁，无既往心血管病，稳定期，已核实血压、吸烟、降压治疗及糖尿病史。美国模型，未在本地校准。

### K03　肾功能与尿白蛋白分级

[NKF · GFR 与白蛋白尿分类](https://www.kidney.org/how-to-classify-ckd)

同批指标 Cr0，另需年龄、性别和 uacr。已选肾功能专项，同期定量尿 UACR，已排除短暂性升高因素，单位为 mg/g。

### K04　KFRE · 肾衰竭风险

[Tangri 等 · JAMA 2016 · 四变量地区校准版](https://doi.org/10.1001/jama.2015.18202)

同批指标 Cr0，另需年龄、性别和 uacr。已确认长期肾病管理地区，成人已确诊稳定 CKD G3–G5，未透析、未移植，无急性肾损伤。已选肾功能专项，核实同期定量尿 UACR（mg/g）。

### G02　代谢综合征 · 五项核对

[中国糖尿病防治指南（2024版）· 代谢综合征](https://cs.medjournals.cn/cn/zhtnbzz/toc/65062)

同批指标 glu、tg、hdl，另需年龄、性别和 waist、sbp、dbp、bpRx、dm。中国非孕成人，同次空腹静脉血浆 GLU 和血脂，腰围与静息血压已规范测量，病史及治疗情况已核实。

### H03　贫血与红细胞大小差异

[MSD · Evaluation of anemia](https://www.merckmanuals.com/professional/hematology/approach-to-the-patient-with-anemia/evaluation-of-anemia)

同批指标 HB0、mcv、rdw。满足输入条件后自动核对。

### H04　贫血与红细胞破坏线索

[ARUP · Hemolytic anemias](https://arupconsult.com/content/hemolytic-anemias)

同批指标 HB0、ret、ldh、IBIL0。成人贫血，同批结果，已排除标本溶血，医生已核实网织红细胞绝对计数也升高。

### W01　中性粒细胞减少分级

[EHA 2023 · Neutropenia](https://pmc.ncbi.nlm.nih.gov/articles/PMC10065839/)

同批指标 neu。成人，NEUT# 为核实的 ANC 绝对值，已确认适用本地人群下限（1.5–1.8）。

### W02　嗜酸性粒细胞增多分级

[MSD · Eosinophilia](https://www.msdmanuals.com/professional/hematology/eosinophilic-disorders/eosinophilia)

同批指标 eos。成人，已核实 EO# 为绝对计数。

### L03　肝细胞癌治疗前 ALBI 分级

[Johnson 等 · JCO 2015 · PMID 25512453](https://pubmed.ncbi.nlm.nih.gov/25512453/)

同批指标 ALB0、tbil。已确诊肝细胞癌的成人，治疗前同次血清检测，已核实胆道梗阻、白蛋白输注等干扰。

### N01　再喂养风险筛查

[NICE CG32 · Box 1](https://www.nice.org.uk/guidance/cg32/chapter/Recommendations)

同批指标 pot 或 phos 或 mg。成人开始营养支持前，至少一项有本地参考下限，已核实采样时间与单位。

### D03　ASCVD 风险增强因素

[中国血脂管理指南 2023 · 风险增强因素](https://pmc.ncbi.nlm.nih.gov/articles/PMC10568545/)

同批指标 apob 或 hscrp。中国成人，医生已确认 ASCVD 一级预防中危，病情稳定，已排除活动性炎症和感染，至少一项有结果。

### E02　高渗状态评估

[JBDS 2023 · HHS](https://pmc.ncbi.nlm.nih.gov/articles/PMC10107355/)

同批指标 na、glu、urea。成人疑似高血糖高渗状态，同次实测 Na、血浆 GLU 和尿素（非 BUN），均为 mmol/L。

### L04　aMAP · 肝细胞癌风险分层

[Fan 等 · J Hepatol 2020 · PMID 32707225](https://pubmed.ncbi.nlm.nih.gov/32707225/)

同批指标 ALB0、tbil、PLT0。成人慢性乙肝，开始抗病毒治疗时的同次基线数据，无肝癌史，已核实年龄、性别及胆红素、白蛋白与血小板的干扰因素。

### L05　APRI · 肝纤维化评估

[WHO 2024 · 慢性乙肝指南 · 无创分期](https://www.ncbi.nlm.nih.gov/sites/books/NBK614988/)

同批指标 ast、PLT0。成人慢性乙肝，抗病毒治疗前稳定期，已核实 AST 本地参考上限，排除急性肝炎及非肝源性 AST 升高或血小板减少。

