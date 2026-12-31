# MedEvidence · 本地循证医学分析与疗效预测

MedEvidence 是一款面向研究人员与医生的本地科研工作台。首个研究场景是用治疗前常规指标预测克罗恩病患者接受英夫利西单抗（IFX）治疗后第 52 周的黏膜愈合。支持检验单 OCR 与 CSV 人工复核、单例和批量分析、加密归档、随访对照与报告打印。

**仅供科研评估。** 未完成独立医生试用和临床效用验证，请勿直接据此诊疗。示例使用合成数据，请勿在提交、Issue、截图或日志中上传真实病例、密钥或检验单。

[下载 Windows x64 科研候选版](https://github.com/UlbertAlainOdle/MedEvidence/releases/tag/v1.0.0) · [安装与备份](MedEvidence/docs/offline.md) · [验收记录](MedEvidence/docs/v1.0-validation.md) · [研究论文](https://doi.org/10.3748/wjg.124353)

![MedEvidence 工作台](MedEvidence/samples/home.png)

## 快速启动

Windows 用户可下载发布页的 ZIP，核对 SHA-256 后完整解压，运行 MedEvidence/MedEvidence.exe。首次打开建议在总览运行自检，再用合成示例体验工作流。

从源码运行可在仓库根目录使用 Python 3.12 和独立虚拟环境。以下命令适用于 Windows PowerShell。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r MedEvidence/requirements.txt
.\.venv\Scripts\python.exe -B MedEvidence/app.py
~~~

默认访问 http://127.0.0.1:17836 。仅从可信来源加载模型。浏览器端归档与访问地址、浏览器配置关联，升级前请备份密文并保存口令。

## 研究边界

- [产品与开发记录](MedEvidence/README.md) · [推理说明](paper_run/README.md) · [IFX 复现基线](MedEvidence/docs/ifx.md)
- 仓库附带推理所需模型和汇总资料，排除原始病例与研究队列。依赖逐例开发集的多变量偏离评估不可用，部分重训和复现实验需要研究者另行授权的数据。
- 独立包使用离线模板，不附带大语言模型。OCR 结果须核对原件、单位和采样批次。干净 Windows 断网测试待完成。

## 许可与引用

自有源码、文档和配套预测模型采用 [MIT](LICENSE)。第三方依赖及引用材料保留各自许可。原始研究数据不在授权范围内。

[随附论文](Web/124353.pdf) 为 Chen AF 等作者的 *Pretreatment prediction of mucosal healing after infliximab therapy in Crohn’s disease using routine clinical data: A multicenter retrospective study*，© Author(s) 2026，[DOI 10.3748/wjg.124353](https://doi.org/10.3748/wjg.124353)。仓库与独立包中的论文存档未经修改，单独遵循 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)，不得商用。商业分发代码或模型时请移除论文或另获授权。
