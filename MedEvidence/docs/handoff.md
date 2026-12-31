# 实施交接

> 新对话请先看[当前交接](start-here.md)。下方从早期版本开始记录，最初分工不代表当前待办。

当前阶段已有 [证据目录](first-batch.md)、[34 字段字典](fields.csv)、[IFX 数据核对](ifx.md) 和 [科研参考函数](../research/reference.py)。工作目录为 MedEvidence。v0.3 已有临时评估工作台与患者预览，无云接口或正式临床批准。以下为最初分工，完成项见文末。

## 可独立分工的任务

1. **前端模型**。用合成病例完成“选领域 → 检验单对照 → 数据确认 → 医生概览 → 患者预览”，日夜主题。模拟错单位、未确认 OCR、肛周皮赘未知和暂停报告。不能将样例概率当真值，不访问患者文件。
2. **后端模型**。为字段字典增加带类型的输入适配层。每个值附标本、时间、单位、参考区间、原始限定符、核对状态。严格枚举 yes/no/unknown 转 bool，不能将字符串 no 直接转为真。K01 的 renal_ok 由确认清单生成。按模块验证单位后调用参考函数，拒绝跨时点复用。先写错误单位和时间冲突测试。
3. **验证模型**。冻结图 3C 原始阈值和分层流程，与主模型分别进行 86 例逐条对照。验证 CSV 和单人表单路径，输出汇总差异。不要修改 paper_run。新增计算需与独立权威算例核对。
4. **研究负责人及临床复核**。核对 IFX 年龄和表 1 的版本差异、皮赘编码、采集单位与许可。确认本院参考区间、危急值和 AGA 情境。其他模型不得替代这一步签署。

## 本机验收

在 MedEvidence 执行以下命令。第一条只用合成数据，后两条需要原目录与授权数据，日志只含汇总。

~~~powershell
python -B -m unittest discover -s research -v
python -B research/audit_ifx.py
python -B ../paper_run/predict.py
~~~

当前三组单测检查 K01 两性参数及年龄，L01 的 1.30、2.67 和相邻分支，H01 的 80、110、120、130 与不适用场景。仅验证参考函数；正式接口还需单位、来源、跨人和跨日集成测试。

## v0.3 更新

已实现原生 HTML/JS + Flask 离线单用户流程，使用当前 Python 环境。四个计算模块接受已核对的固定单位，图 3C 已冻结，86 例推理回放完成。新增验证命令如下。

~~~powershell
python -B research/replay.py
python -B research/browser_test.py
~~~

浏览器测试另需 Playwright 和本机 Chrome。加 --samples 会用合成病例覆盖示例 PDF。下一步优先加检验单识别与逐项复核、单位适配和时间批次校验，再完善真实审核流程与适用域研究。未开发云功能。

## 报告与单位更新

表单、检验表格、SHAP 特征名沿用缩写，医生正文中文。K01 已实现 G1–G5（含 G3a、G3b），五个边界按未舍入值判定。SCr、Hb、ALB、CRP 支持原单位选择；数值与区间按同一原单位比较，换算后的标准值传给模型。接口要求已填检验值同时提交 units 字典。其余项目暂时只接受字典单位。尚无跨时间匹配或 OCR 功能。

## v0.4 检验与范围核对

新增 docs/routine.csv。仅常规检验以 R 传入，页面过滤不移除已填结果，用户确认后提交。双侧与单侧参考区间均按闭区间比较。校验白细胞相关计数、胆红素、总蛋白及 HDL-C 与 TC 的逻辑关系，相关冲突暂停 IFX。未配置危急值或默认诊断。
research/build_limits.py 仅从 train_split.csv 生成 13 项单变量极值，models/development_limits.json 不含病例行。与冻结管线的截断值分开核对。未进行联合分布检测，不能作置信度使用。8 项单元测试、浏览器脚本和 86 例回放通过。

## v0.6 本机 OCR 与扩展计算

- local_scan.py + ui/scan.js 实现内存中逐页识别，限制页面尺寸及请求体，RapidOCR ONNX 模型从本地加载。仅规则匹配且通过检查的行可勾选。OCR 分数 0.92 和全页清晰度阈值为原型启发式，不是验证过的临床指标。当前不自动识别身份或日期，不将参考区间自动带入。
- python -B research/ocr_fixture.py 生成合成报告，python -B research/check_scan.py 测试图片、PDF、模糊、错列、符号、单位、重复、跨站拒绝及二次确认。需要 Chrome 和 Playwright。下一步需在授权的多院版式上验证错值率和漏项率。
- E01 仅确认本院允许以血清 TCO₂ 近似 HCO₃⁻ 时使用。参见 [Clinical Methods](https://www.ncbi.nlm.nih.gov/books/NBK308/)。P01 估算 GLB 不传给 P02。三项均不自动判读高低，不参与 IFX 模型。

## v0.7 IFX 偏离分析

- 运行 python -B research/evaluate_domain.py 仅重建 docs/domain-results.json 与同名 Markdown。模型只读，固定 106 例参照。先读 docs/domain.md。研究页显示回放汇总，不能把内部和外部合并作为确认性证据。
- 本机指纹依赖原始固定划分文件，部署到其他机器时禁止把患者级 CSV 随程序分发。若没有原始参照则本功能不可用。研究汇总与实时个人评分分离。
- 患者档案和随访仅为早期候选想法，用户未要求开启保存。维持临时会话。

## v0.8 新增规则及稳定性

- [8 条新规则与质控说明](extended.md) 与 [稳定性结果](stability-results.md)。不接入语言模型，不建档。研究界面从本机 JSON 读取汇总。
- 在 MedEvidence 目录运行 python -B research/stability.py 需要原开发环境及 CUDA，写入 docs/stability-results.json。再运行 python -B research/report_stability.py 刷新 Markdown。仅重排报告时执行后者即可。
- 运行 python -B research/export_coverage.py 更新覆盖表和规则清单。验证命令为 python -B -m unittest discover -s research、python -B research/replay.py、python -B research/browser_test.py。

## v0.9 慢乙肝与双版报告

- [aMAP 与 APRI 证据、场景和测试](hepatitis.md)。测试命令沿用 v0.8，运行 python -B research/browser_test.py --hep-preview 另存两张合成报告截图。未改 IFX 模型，未接入语言模型。
- 医生和患者摘要按已实际出具的结果生成。有录入冲突时，摘要先提示复核。两项新增评分均为研究候选，未做本地独立验证。

## v0.10.0 心肾代谢

见 [模型与核对规则](cardiorenal.md)。沿用 v0.8 测试命令，另运行 python -B research/five_cases.py，浏览器测试加 --risk-preview 可更新合成摘要截图。已通过 41 项单元测试、网页流程及原 86 例 IFX 一致性回放。无新增独立临床验证。

## v0.11.0 地区与适用性

长期遵循 [人群适配规范](evidence.md#人群适配-p)。策略见 research/population.py。不得给族裔统一赋权，默认不采集。KFRE 版本由明确诊疗地确定。前后端均检查地区未知场景。按原流程回归并用 --risk-preview 更新摘要。

## v0.12.0 研究卡片

ui/studies.js 统一医生结果与未运行说明。新增规则需同步检查条件提示、状态原因和四项维度。运行 python -B research/browser_test.py --cards 更新合成图片，验证 31 项卡片、折叠、移动端和不适用时打印内容。

## v0.12.1 IFX 折叠详情

ui/domain.js 的 ifxAlert 置于折叠区外，ifxSections 内含四个分区。rarePosition 是展示参数，不参与推理或证据评级。运行 python -B research/browser_test.py --ifx-preview 验证提示常驻、手机布局、完整打印和折叠状态恢复。其他模型做贡献解释前需登记参照、解释尺度和还原检查。

## v0.12.2 适配说明和地区选项

前后端共用 research/regions.json，中文名称来自本机 Babel 的 zh_Hans 地区目录，按大区组织。地区映射及未自动匹配清单见 research/population.py。医生版每张研究卡片保留一行适配说明。新增个体解释遵照 docs/evidence.md 的来源约束。

## v0.15.1 联合分析录入

上下两个添加入口共用清单，选项可随时移除。removedPlans 记录当前表单明确排除的条目，提交 excluded，服务端过滤联合结果，报告排除对应的未运行卡片。保留共享数据和独立质控，重新勾选或表单重置后恢复。

ui/entry.js 中的选择与 ui/main.js 的医学条件确认分开管理。新增研究时检查 /rules 的 keys、extra、any_input，以及 planModule、planContext、planBounds 和 matches 的对应条件。不得将资料选择直接写入 checked。浏览器测试覆盖 27 项的检验与补充字段、共享输入、选填分组、模板、取消和重新确认。

## v0.14.0 新建评估

ui/entry.js 实现两套独立地区联动与模拟数据。research/regions.json 的亚洲 · 中国组仅提供第三级目录，国家代码 cn 位于东亚。上级变化时清空下级，提交末级代码。P 图例保留在医学依据。修改检验目录后检查综合示例字段及模拟区间，运行 python -B research/browser_test.py --entry-preview --samples 更新预览。

## v0.13.1 地区分级

P1 同国绿，P2 同洲跨国黄，P3 跨洲红，PU 未知灰。旧版 P 定义已停用。KFRE 版本、aMAP 多地区提示与临床排除条件不使用地理等级。

## v0.13.0 地理对照

两份目录按洲分组。中国大陆七大区为产品展示约定，江苏已并入华东，兼容旧 js 输入。IFX 改用 homeRegion，careRegion 仅用于 KFRE 长期肾病管理地区。跨区、跨国和跨洲不按距离给分。当前各模型均不按族裔调分，不收集无明确用途的族裔信息。新模型须区分研究队列背景、公式实际输入和本地验证。

## v0.17.0 检测目录

ui/catalog.js 汇总 need、联合规则和 /regional-spec 的地区版本字段。新增检测时同步检查总览搜索、批量按行筛选及医学依据。/ifx-paper 仅提供固定 Web/124353.pdf。使用 python -B research/catalog_browser_test.py --samples 更新合成截图，核对文献链接见 link-check.md。 

## v0.18.0

见 [科研与随访](validation.md)。入口 ui/research.js、research/validation.py。回归命令 python -B -m unittest discover -s research、python -B research/batch_general_browser_test.py、python -B research/browser_test.py、python -B research/five_cases.py。使用合成数据，不向预测路径合并结局。后续仍需多时间点管理、多院 OCR 验证及离线安装环境测试。AI 暂缓。

## v0.19.0

多时间点图和两次对照复用 ui/research.js。research/check_scan.py 覆盖合成 PNG、PDF、双栏令牌和区间确认。research/browser_test.py --samples 输出精简与完整报告。

Windows x64 构建使用纯净 Python 3.12 环境，按 requirements.txt 安装依赖，另装 pyinstaller 6.22.3 与 opencv-python 4.10.0.84。运行 python build_windows.py 构建到 release/MedEvidence。用开发环境执行 python -B research/package_release.py 生成 ZIP 并在临时目录启动核对。构建不覆盖已有同名输出。发布前确认目录无原始病例、开发集、密钥和临时文件。开发版使用训练参照，独立包禁用多变量个体偏离。

## v0.20.0

ui/shell.js 负责外观、章节跳转和合成自检。运行 python -B research/shell_browser_test.py 生成日夜预览并核对小屏。research/five_cases.py 仅提取正文，排除工具栏的章节选项。试用安排见 [医生试用清单](pilot.md)。

构建环境沿用 0.19.0，当前输出 release/0.20.0/MedEvidence。python -B research/package_release.py 生成独立 ZIP、启动测试和校验文件。已有 ZIP 使用 --verify-only 复测。python -B research/check_install.py 在临时用户目录重定向桌面路径，测试安装、快捷方式和拒绝覆盖。已在开发机完成，未在第二台干净 Windows 上测试。开发队列未打包。尚未进行临床试用或接入 AI。

## v1.0.0 Research

[候选包验收记录和复测步骤](v1.0-validation.md) · [安装与备份](offline.md)。保留 0.20.0 归档回退路径。干净 Windows 断网验收和独立医生试用待完成。
