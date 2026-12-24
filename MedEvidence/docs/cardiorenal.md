# 心血管、肾脏与代谢 · v0.10.0

[计算实现](../research/cardiorenal.py) · [边界测试](../research/test_cardiorenal.py) · [合成示例](../samples/risk.png)

在新建评估中展开“心血管、肾脏与代谢 · 补充资料”。只录入本次需要的字段，未知病史不推断为阴性。常规血检仍为 71 项。SBP、DBP、WC、尿 UACR、OGTT 2h、降压治疗、当前吸烟和糖尿病史另列，尿检和病史不参与 IFX。每次编辑后重新勾选适用条件。四项均为候选，未独立临床发布审核。

## V01 · Framingham

[Framingham 官方系数表，Primary Model](https://www.framinghamheartstudy.org/fhs-for-researchers/fhs-risk-functions/cardiovascular-disease-10-year-risk/) · [原始研究](https://pubmed.ncbi.nlm.nih.gov/18212285/)

30–74 岁、无既往心血管疾病者，按性别使用不同的 Cox 系数。TC 和 HDL-C 从 mmol/L 乘 38.67 换算为 mg/dL。年龄、TC、HDL-C、SBP 取自然对数，按治疗状态选择 SBP 系数，再加入当前吸烟与已知糖尿病。男性基线生存率 0.88936、中心值 23.9802，女性 0.95012、26.1931。报告展示代入值和中心化后的线性预测值。原文女性算例为 61 岁，TC 180、HDL-C 47 mg/dL，未治疗 SBP 124 mmHg，吸烟、无糖尿病，结果约 10.5%。

终点为十年内首次广义心血管事件，包含心衰等事件，不得作为中国 ASCVD 风险或自动定药依据。候选 B，AD-1，原模型来自美国，尚未在本地校准。若需中国绝对风险须另行引入及核验适用模型。

## K03 与 K04 · 尿白蛋白及肾衰竭风险

[美国国家肾脏基金会分类表](https://www.kidney.org/how-to-classify-ckd) · [KFRE 多队列研究](https://doi.org/10.1001/jama.2015.18202) · [非北美方程](https://cdn-links.lww.com/permalink/jsn/c/jsn_32_5_2022_12_07_ramspek_2020071077_sdc1.pdf) · [中国城市社区验证研究](https://pmc.ncbi.nlm.nih.gov/articles/PMC11059393/)

K03 为标准分级，候选 A，无分布评分。使用定量尿白蛋白肌酐比 mg/g，不能直接填入 mg/mmol、尿蛋白浓度或试纸等级。按所引表格 A1 为低于 30，A2 为 30 至 300，A3 为超过 300。单次检测不能确诊慢性肾病。

K04 候选 B，AD-1。按已确认的长期肾病管理地区选择版本，限已确诊且稳定的成人 CKD G3–G5、未透析或移植。使用本系统 CKD-EPI 2021 肌酐公式的未舍入值，未将联合公式代入。eGFRcr ≥60 时暂停。不从一次肌酐值推断病程。模型终点为接受透析或肾移植。中国队列文献仅作背景，未验证本软件及本地校准。

线性项 z = −0.2201 × (年龄/10 − 7.036) + 0.2467 × (男性编码 − 0.5642) − 0.5567 × (eGFRcr/5 − 7.222) + 0.4510 × (ln UACR − 5.137)。风险 = 1 − S ^ exp(z)，2 年和 5 年的 S 在非北美版为 0.9832 和 0.9365，在[北美版](https://cscc-sccc.ca/wp-content/uploads/Roundtables/2016_17/20161027.pdf)为 0.9751 和 0.9240。长期肾病管理地区未知则暂停。不得从长期居住地、族裔或姓名推断诊疗地。

## G02 · 代谢综合征

[中国糖尿病防治指南（2024版）第十九章](https://cs.medjournals.cn/cn/zhtnbzz/toc/65062)。候选 A，规则核对不计算分布位置。限中国非孕成人。五项满足至少三项，计数不折算为概率。WC 男 ≥90 或女 ≥85 cm。血糖项为 GLU ≥6.1 mmol/L、OGTT 2h ≥7.8 mmol/L 或已确诊糖尿病并治疗。血压项为 SBP ≥130、DBP ≥85 mmHg 或高血压已治疗。空腹 TG ≥1.70、HDL-C <1.04 mmol/L 分别计一项。仅满足两项且血糖项需进一步核实者不判为阴性。

## 测试范围

合成示例为 60 岁男性，非吸烟、无糖尿病，已接受降压治疗。SBP/DBP 142/86，WC 94，UACR 460，SCr 176.8 µmol/L，TC 5.4、HDL-C 1.1、TG 1.9、GLU 6.3 mmol/L。计算和界面回归测试不提供临床有效性证据。录入上下限仅用于拦截明显单位或数量级错误，不是模型开发范围或正常值。没有用 IFX 开发样本分布推断其他研究的可信度。
