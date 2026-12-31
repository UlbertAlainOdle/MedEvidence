# MedEvidence 新对话交接

当前开发源码与离线候选包均为 **v1.0.0 Research**。先查看根目录 `AGENTS.md` 和 [README](../README.md)，再对照当前源码、最近改动及用户新要求。版本不同或工作区有未发布修改时，保留这些改动，先核实差异。历史记录见 [handoff.md](handoff.md)，早期任务可能早已完成。

## 可直接复制的开场白

> 请继续维护 <项目根目录> 下的 MedEvidence。先读根目录 AGENTS.md、MedEvidence/README.md 和 MedEvidence/docs/start-here.md，忽略 Web/AGENTS.md。核对当前版本和上次交接后的修改。请用合成示例实际走一遍这次涉及的流程，简要说明发现，再直接完成修改、回归测试和文档更新。保留已有功能和研究文件。未经我另行要求，只使用本地语言模型，暂缓模型重训。本次任务是【替换为你的目标】。

若暂时没有指定功能，可以把最后一句替换成下面这段。

> 本次请按 docs/pilot.md 做一轮开发者模拟试用，优先查找可能让医生误读、漏看异常或把旧结果当成新结果的地方。先复现再修复，记录改前改后的差异和仍需真人判断的事项。不要将模拟试用写成临床验证。

## 当前可以从哪里开始

在项目根目录打开 PowerShell。日常开发编辑 `MedEvidence/` 下的源码，避免修改 `release/` 中的打包副本。

```powershell
Set-Location MedEvidence
.\Start.cmd
```

默认地址为 `http://127.0.0.1:17836`。启动器优先使用本机 Anaconda Python。开发版和独立版默认共用端口，切换前确认哪个进程正在运行。浏览器归档与浏览器配置及访问地址关联，换端口后可能看不到原归档。测试用独立浏览器配置和合成数据。

| 想改什么 | 优先查看 |
|---|---|
| 工作台、导航、主题、密度、自检 | [index.html](../ui/index.html)、[style.css](../ui/style.css)、[shell.js](../ui/shell.js) |
| 本地语言模型 | [接入说明](local-language.md)、[推理进程](../local_language.py)、[沟通提纲](../ui/local_language.js) |
| 单例、联合分析、报告、医学依据 | [entry.js](../ui/entry.js)、[main.js](../ui/main.js)、[studies.js](../ui/studies.js)、[catalog.js](../ui/catalog.js) |
| 计算、字段、证据 | [app.py](../app.py)、[research](../research/)、[字段定义](fields.csv)、[常规检验](routine.csv)、[证据规范](evidence.md) |
| 批量、归档、随访、结局验证 | [workspace.js](../ui/workspace.js)、[batch_plan.js](../ui/batch_plan.js)、[research.js](../ui/research.js)、[batch.py](../research/batch.py)、[验证说明](validation.md) |
| 检验单识别 | [local_scan.py](../local_scan.py)、[scan.js](../ui/scan.js)、[合成检验单](../samples/ocr.pdf) |
| IFX 模型与偏离分析 | [复现基线](ifx.md)、[推理说明](../../paper_run/README.md)、[偏离研究](domain.md)、[公开资料核对](public-ifx.md) |

## 需要延续的产品决定

- 优先本机离线使用。默认临时会话，持久保存由用户主动加密归档。禁止将患者原图、逐例指标、病历、密钥放进外部请求、截图、测试、日志或发布包。AI 辅助在本机优先使用 GPU，4B 生成沟通问题，14B 仅保留设计和模拟测试，按要求不部署，可用[患者解读草稿](../ui/patient_draft.js)汇总单例结果、关联指标、依据与医生复核清单，云端 API 方案已废止。
- 医生表格和 SHAP 沿用 Hb、SCr 等英文缩写，解释用自然中文。医生看结局、时间、数值、依据及限制，患者看通俗解释。保留绿黄红与文字提示，缺失或无法评估不能显示为正常。
- 联合分析能自由勾选和取消，所需字段自动加入“专项所需”。不要强制填完常规检验。批量按单行能支持的检测筛选，不能把不同患者的字段拼齐。OCR 模糊值和区间需复核。
- 区分个体预测、研究总体表现、证据等级、个体适用性和地理对照。P 级仅表示地理差异。现有模型不按族裔调分。不自行合并论文、按数量加分或自创 SHAP 解释。内部规则与外部医学依据分开。
- IFX 主模型分类和论文高低应答分层分别核对。保护 `paper_run/` 中的冻结模型，日常推理无需重训。独立包不带原始开发队列，个体多变量偏离不可用，开发版可用。两者都不能据此宣称已经验证临床效用。

## 怎样验证改动

在 `MedEvidence/` 下按改动范围选跑。浏览器脚本使用 Playwright 和 Chrome。部分脚本会更新合成截图，运行前查看输出位置。

```powershell
python -B -m unittest discover -s research
python -B research/check_v022.py
python -B research/check_followup.py
python -B research/five_cases.py
python -B research/browser_test.py
python -B research/shell_browser_test.py
python -B research/catalog_browser_test.py
python -B research/batch_general_browser_test.py
python -B research/batch_mapping_browser_test.py
python -B research/check_scan.py
```

v0.20.0 交付时记录了 84 项测试及五例回归通过。以上是复测命令，后续交接请单独写明当次实际运行结果。改源码不会自动更新 ZIP。发布时按 [构建记录](handoff.md#v0200) 核对版本号、输出路径、安装脚本和包内资源，保留旧版本。

## 下一步建议

按[三阶段收尾计划](release-plan.md)推进。先查阅[开发版验收回顾](project-review-current.md)。[第一阶段验收](v0.21-validation.md)已完成，旧包仍存在血脂对照问题。[v0.22 开发者走查](v0.22-validation.md)已通过。真人医生独立试用、校准映射和原始阈值寻优记录仍待核对。[v1.0 离线候选包已通过本机测试](v1.0-validation.md)，下一步在干净 Windows 断网复验并记录结论。

1. 按[医生试用清单](pilot.md)做模拟走查，再由医生独立试用。重点观察报告切换、异常定位、单位修正后旧结果失效、不同患者随访隔离。
2. 按[文献链接清单](link-check.md)重新核对当前页面。v0.17.0 有 17 个地址未确认可直达，受限或超时与确认失效应分开记录。
3. 在另一台干净 Windows 设备验证安装、离线运行和备份恢复。开发机临时目录测试已完成。多院 OCR 和真实临床效用仍需合适的数据、授权及人员参与。

每次交接更新基线版本、已改文件、已跑测试、尚未验证事项和最新交付位置。把新决定同步到对应专题文档，避免只留在聊天记录里。
