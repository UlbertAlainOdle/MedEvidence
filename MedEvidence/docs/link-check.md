# 医学依据页链接核对 · v0.17.0

**开发版更新**　IFX 改为优先提供[期刊全文](https://www.wjgnet.com/1007-9327/full/v33/i6/124353.htm)，另列 [DOI](https://doi.org/10.3748/wjg.124353) 和本地存档。本轮已核对期刊题名、卷期、文章号与 DOI 字符串。下表统计保留 v0.17.0 当时的结果。

从页面实际生成的超链接去重后得到 53 个地址。仅访问公开来源和本机论文，未提交病例。1 个本地 PDF、10 个外部地址在本机 Chrome 中返回目标页，另有 25 个通过 HTTP 或网页检索读取。其余 17 个受浏览器验证、拒绝访问或超时影响，无法保证从本机直接打开。能读取页面不等于能免费下载全文。

部分期刊原文和 PubMed 摘要相互补充。中国糖尿病防治指南的原链接指向整期目录，另提供指南 PDF。IFX 使用本机论文。地区模型参数附件不计入此页，旧报告中的剑桥附件曾出现超时或服务器错误。

| 序号 | 来源 | 本次核对 |
|---|---|---|
| 1 | [本地 IFX 论文](../../Web/124353.pdf) | 本地 PDF 接口已返回原文 |
| 2 | [pubmed.ncbi.nlm.nih.gov · 34554658](https://pubmed.ncbi.nlm.nih.gov/34554658/) | 访问受限或超时，未确认直达 |
| 3 | [www.kidney.org · how-to-classify-ckd](https://www.kidney.org/how-to-classify-ckd) | Chrome 已返回目标页面 |
| 4 | [pubmed.ncbi.nlm.nih.gov · 36727674](https://pubmed.ncbi.nlm.nih.gov/36727674/) | 网页检索工具已读取目标页 |
| 5 | [www.who.int · 9789240088542](https://www.who.int/publications/i/item/9789240088542) | Chrome 已返回目标页面 |
| 6 | [www.mayocliniclabs.com · 113632](https://www.mayocliniclabs.com/test-catalog/overview/113632) | 网页检索工具已读取目标页 |
| 7 | [www.ncbi.nlm.nih.gov · NBK204](https://www.ncbi.nlm.nih.gov/books/NBK204/) | 访问受限或超时，未确认直达 |
| 8 | [medlineplus.gov · total-protein-and-albumin-globulin-a-g-ratio](https://medlineplus.gov/lab-tests/total-protein-and-albumin-globulin-a-g-ratio/) | 网页检索工具已读取目标页 |
| 9 | [www.nice.org.uk · Recommendations](https://www.nice.org.uk/guidance/ng239/chapter/Recommendations) | HTTP 已返回页面或 PDF |
| 10 | [www.kidney.org · ckd-epi-creatinine-cystatin-equation-2021](https://www.kidney.org/professionals/ckd-epi-creatinine-cystatin-equation-2021) | 网页检索工具已读取目标页 |
| 11 | [www.msdmanuals.com · evaluation-of-anemia](https://www.msdmanuals.com/professional/hematology/approach-to-the-patient-with-anemia/evaluation-of-anemia) | Chrome 已返回目标页面 |
| 12 | [www.mayocliniclabs.com · 2503](https://www.mayocliniclabs.com/test-catalog/Overview/2503) | 网页检索工具已读取目标页 |
| 13 | [doi.org · jjad108](https://doi.org/10.1093/ecco-jcc/jjad108) | 网页检索工具已读取目标页 |
| 14 | [pubmed.ncbi.nlm.nih.gov · 37351850](https://pubmed.ncbi.nlm.nih.gov/37351850/) | 访问受限或超时，未确认直达 |
| 15 | [pmc.ncbi.nlm.nih.gov · PMC10568545](https://pmc.ncbi.nlm.nih.gov/articles/PMC10568545/) | 网页检索工具已读取目标页 |
| 16 | [pubmed.ncbi.nlm.nih.gov · 36925135](https://pubmed.ncbi.nlm.nih.gov/36925135/) | 网页检索工具已读取目标页 |
| 17 | [doi.org · dc26-S002](https://doi.org/10.2337/dc26-S002) | 访问受限或超时，未确认直达 |
| 18 | [pubmed.ncbi.nlm.nih.gov · 41358893](https://pubmed.ncbi.nlm.nih.gov/41358893/) | 访问受限或超时，未确认直达 |
| 19 | [pmc.ncbi.nlm.nih.gov · PMC9936988](https://pmc.ncbi.nlm.nih.gov/articles/PMC9936988/) | 访问受限或超时，未确认直达 |
| 20 | [pubmed.ncbi.nlm.nih.gov · 35899384](https://pubmed.ncbi.nlm.nih.gov/35899384/) | 访问受限或超时，未确认直达 |
| 21 | [arupconsult.com · prolonged-clotting-time-evaluation](https://arupconsult.com/content/prolonged-clotting-time-evaluation) | Chrome 已返回目标页面 |
| 22 | [www.framinghamheartstudy.org · cardiovascular-disease-10-year-risk](https://www.framinghamheartstudy.org/fhs-for-researchers/fhs-risk-functions/cardiovascular-disease-10-year-risk/) | 网页检索工具已读取目标页 |
| 23 | [doi.org · jama.2015.18202](https://doi.org/10.1001/jama.2015.18202) | 访问受限或超时，未确认直达 |
| 24 | [pubmed.ncbi.nlm.nih.gov · 26757465](https://pubmed.ncbi.nlm.nih.gov/26757465/) | 网页检索工具已读取目标页 |
| 25 | [cs.medjournals.cn · 65062](https://cs.medjournals.cn/cn/zhtnbzz/toc/65062) | Chrome 已返回目标页面 |
| 26 | [files.sciconf.cn · 20250120111901_47273.pdf](https://files.sciconf.cn/master/50/33230/202501/20250120111901_47273.pdf) | 网页检索工具已读取目标页 |
| 27 | [www.merckmanuals.com · evaluation-of-anemia](https://www.merckmanuals.com/professional/hematology/approach-to-the-patient-with-anemia/evaluation-of-anemia) | Chrome 已返回目标页面 |
| 28 | [arupconsult.com · hemolytic-anemias](https://arupconsult.com/content/hemolytic-anemias) | Chrome 已返回目标页面 |
| 29 | [pmc.ncbi.nlm.nih.gov · PMC10065839](https://pmc.ncbi.nlm.nih.gov/articles/PMC10065839/) | 访问受限或超时，未确认直达 |
| 30 | [pubmed.ncbi.nlm.nih.gov · 37008163](https://pubmed.ncbi.nlm.nih.gov/37008163/) | 访问受限或超时，未确认直达 |
| 31 | [www.msdmanuals.com · eosinophilia](https://www.msdmanuals.com/professional/hematology/eosinophilic-disorders/eosinophilia) | Chrome 已返回目标页面 |
| 32 | [pubmed.ncbi.nlm.nih.gov · 25512453](https://pubmed.ncbi.nlm.nih.gov/25512453/) | 访问受限或超时，未确认直达 |
| 33 | [www.nice.org.uk · Recommendations](https://www.nice.org.uk/guidance/cg32/chapter/Recommendations) | HTTP 已返回页面或 PDF |
| 34 | [pmc.ncbi.nlm.nih.gov · PMC10107355](https://pmc.ncbi.nlm.nih.gov/articles/PMC10107355/) | 访问受限或超时，未确认直达 |
| 35 | [pubmed.ncbi.nlm.nih.gov · 36370077](https://pubmed.ncbi.nlm.nih.gov/36370077/) | 访问受限或超时，未确认直达 |
| 36 | [pubmed.ncbi.nlm.nih.gov · 32707225](https://pubmed.ncbi.nlm.nih.gov/32707225/) | 访问受限或超时，未确认直达 |
| 37 | [www.ncbi.nlm.nih.gov · NBK614988](https://www.ncbi.nlm.nih.gov/sites/books/NBK614988/) | Chrome 已返回目标页面 |
| 38 | [doi.org · CIRCULATIONAHA.109.192644](https://doi.org/10.1161/CIRCULATIONAHA.109.192644) | 访问受限或超时，未确认直达 |
| 39 | [pubmed.ncbi.nlm.nih.gov · 19805654](https://pubmed.ncbi.nlm.nih.gov/19805654/) | 网页检索工具已读取目标页 |
| 40 | [www.nhlbi.nih.gov · diagnosis](https://www.nhlbi.nih.gov/health/blood-cholesterol/diagnosis) | 网页检索工具已读取目标页 |
| 41 | [medlineplus.gov · cholesterollevelswhatyouneedtoknow.html](https://medlineplus.gov/cholesterollevelswhatyouneedtoknow.html) | Chrome 已返回目标页面 |
| 42 | [www.nhlbi.nih.gov · atp-3-cholesterol-full-report.pdf](https://www.nhlbi.nih.gov/files/docs/resources/heart/atp-3-cholesterol-full-report.pdf) | HTTP 已返回页面或 PDF |
| 43 | [doi.org · ehae609](https://doi.org/10.1093/eurheartj/ehae609) | 网页检索工具已读取目标页 |
| 44 | [pubmed.ncbi.nlm.nih.gov · 39217477](https://pubmed.ncbi.nlm.nih.gov/39217477/) | 网页检索工具已读取目标页 |
| 45 | [doi.org · ehab309](https://doi.org/10.1093/eurheartj/ehab309) | 网页检索工具已读取目标页 |
| 46 | [pubmed.ncbi.nlm.nih.gov · 34120177](https://pubmed.ncbi.nlm.nih.gov/34120177/) | 网页检索工具已读取目标页 |
| 47 | [academic.oup.com · 6358713](https://academic.oup.com/eurheartj/article/42/34/3227/6358713) | 网页检索工具已读取目标页 |
| 48 | [doi.org · ehw152](https://doi.org/10.1093/eurheartj/ehw152) | 网页检索工具已读取目标页 |
| 49 | [pubmed.ncbi.nlm.nih.gov · 27235445](https://pubmed.ncbi.nlm.nih.gov/27235445/) | 访问受限或超时，未确认直达 |
| 50 | [pmc.ncbi.nlm.nih.gov · PMC11150976](https://pmc.ncbi.nlm.nih.gov/articles/PMC11150976/) | 访问受限或超时，未确认直达 |
| 51 | [pubmed.ncbi.nlm.nih.gov · 38123343](https://pubmed.ncbi.nlm.nih.gov/38123343/) | 网页检索工具已读取目标页 |
| 52 | [doi.org · jat.61960](https://doi.org/10.5551/jat.61960) | 网页检索工具已读取目标页 |
| 53 | [www.jstage.jst.go.jp · en](https://www.jstage.jst.go.jp/article/jat/30/12/30_ER61960/_html/-char/en) | 网页检索工具已读取目标页 |
