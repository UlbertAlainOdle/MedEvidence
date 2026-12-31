let tests=[]
function inputCatalog(){
 const labs=new Set(fields.map(x=>x[0]))
 const make=(id,title,keys,info)=>({id,title,labs:keys.filter(k=>labs.has(k)),context:keys.filter(k=>!labs.has(k)&&!Object.values(flags).includes(k)),...info})
 return [
 ...Object.keys(names).map(k=>make(k,names[k],need[k],{kind:'专项',gate:flags[k],condition:labels[k]})),
 ...rules.map(r=>make(r.id,r.title,[...new Set([...r.keys,...r.extra,...planContext(r),...(need[planModule(r)]||[]),...(r.id==='K04'?['careRegion']:[])])],{kind:'联合分析',any:r.any_input,condition:r.gate,bounds:planBounds(r),parent:planModule(r)})),
 ...regionalSpec.variants.map(v=>make(v.id,v.title.split(' · ')[0].startsWith('SCORE2')?v.title.split(' · ')[0]:v.title,[...v.required,'homeRegion'],{kind:'地区研究',codes:v.codes,gate:v.gate,condition:regionalSpec.gates[v.gate],variant:v}))
 ]
}
function supported(test,d){
 const has=k=>d[k]!=null&&d[k]!==''
 return (!test.codes||!has('homeRegion')||test.codes.includes(d.homeRegion))&&(test.any?test.labs.some(has):test.labs.every(has))
}
function scopeFor(rows){
 const found=tests.filter(t=>rows.some(r=>r.payload&&supported(t,r.payload.data)))
 const keys=new Set(found.flatMap(t=>[...t.context,t.gate]))
 if(found.some(t=>['I','V01','G02','D02','D03'].includes(t.id)))keys.add('homeRegion')
 if(found.some(t=>t.id==='G02'||t.gate==='regionalMets'))keys.add('ogtt')
 if(found.some(t=>t.id==='G01'))keys.add('dm')
 if(found.some(t=>t.id==='H'))keys.add('smoke')
 return {ids:new Set(found.map(t=>t.id)),filter:spec=>Object.fromEntries(Object.entries(spec).filter(([k])=>keys.has(k)))}
}
const keyPoints={
 I:'主模型估计 IFX 治疗第 52 周黏膜愈合概率，本地复现以 57% 分类。图 3C 高低应答组另按分层模型计算。',
 K:'按 SCr、年龄和性别估算 eGFR，报告 G1 至 G5 分级。单次结果不能判断慢性病程。',
 L:'FIB-4 低于 1.30 进入低风险分支，1.30 至 2.67 建议二级评估，高于 2.67 提示较高风险。',
 H:'本版适用人群中，Hb 低于 80 g/L 为重度，80 至不足 110 为中度。轻度范围为女性 110 至不足 120、男性 110 至不足 130 g/L。',
 E01:'AG ≈ Na − Cl − TCO₂，使用同次血清结果，不计入钾。',P01:'总蛋白减去白蛋白，核对球蛋白。',P02:'A/G = ALB ÷ GLB，使用相同单位。',
 B01:'按 NICE 表 1 区分总 B12 缺乏、结果不确定及缺乏可能性低。',K02:'联合 SCr 和 CysC 估算 eGFR，可与肌酐单独估值对照。',
 H02:'Hb 达到贫血范围后，按 MCV 描述红细胞大小。',T01:'TSAT = Fe ÷ TIBC × 100%，用于核对实测结果。',
 I03:'在已确认炎症的 IBD 贫血患者中，结合 Ferritin 和 TSAT 判断缺铁与慢性病贫血并存的可能。',
 D01:'non-HDL-C = TC − HDL-C。',D02:'按中国指南表 4 核对一级预防低危人群血脂水平。',G01:'分别核对空腹 GLU 和 HbA1c，两项分层不一致时提示复核。',
 L02:'R = (ALT ÷ ALT 上限) ÷ (ALP ÷ ALP 上限)，提示肝损伤生化模式。',C01:'分别核对 PT 和 APTT 是否超过本地上限，提示延长组合。',
 V01:'估算未来 10 年首次心血管事件风险，终点包括心衰，不能套用 ASCVD 治疗阈值。',K03:'结合 eGFR 与 UACR，分别报告 G 分级和 A 分级。',K04:'估算稳定 CKD G3–G5 患者未来 2 年和 5 年透析或肾移植风险。',
 G02:'核对腰围、血压、血糖、TG、HDL-C 五项，至少三项符合时提示达到筛查标准。',
 H03:'贫血时结合 MCV 与 RDW-CV 判断红细胞大小差异。',H04:'联合核对网织红细胞、LDH 与 IBIL，提示红细胞破坏线索。',
 W01:'以 ANC 绝对计数与本地下限判断中性粒细胞减少并分级。',W02:'按嗜酸性粒细胞绝对计数分级，不能仅凭百分比判断。',
 L03:'用 ALB 和 TBIL 计算治疗前 ALBI 分级。',N01:'开始营养支持前核对低钾、低磷或低镁，仅覆盖电解质相关条件。',D03:'核对 ApoB 或 hs-CRP 相关风险增强因素。',E02:'用 2 × Na + GLU + 尿素估算渗透浓度，结合临床情况复核。',
 L04:'按年龄、性别、ALB、TBIL 与 PLT 计算 aMAP 风险组，分值不能解读为个人概率。',L05:'APRI = (AST ÷ AST 上限) × 100 ÷ PLT，用于慢乙肝无创纤维化筛查。'
}
function refLink(url,title){
 return '<a target="_blank" rel="noopener noreferrer" href="'+safeText(url)+'">'+safeText(title)+' ↗</a>'
}
const ifxPaper={
 title:'Pretreatment prediction of mucosal healing after infliximab therapy in Crohn’s disease using routine clinical data: A multicenter retrospective study',
 citation:'Chen AF 等 · World J Gastroenterol. 2027;33(6):124353',
 full:'https://www.wjgnet.com/1007-9327/full/v33/i6/124353.htm',
 doi:'10.3748/wjg.124353'
}
function ifxLinks(){
 return [[ifxPaper.full,'期刊全文'],['https://doi.org/'+ifxPaper.doi,'DOI'],['/ifx-paper','本地存档 PDF']].map(([u,n])=>refLink(u,n)).join('　')
}
function references(t){
 if(t.id==='I')return ifxLinks()
 const pm=id=>'https://pubmed.ncbi.nlm.nih.gov/'+id+'/'
 const primary={K:pm(34554658),L:pm(36727674),H:'https://www.who.int/publications/i/item/9789240088542'}
 const r=t.variant||rules.find(x=>x.id===t.id)
 const links=[[primary[t.id]||r.url,({K:'CKD-EPI 2021 · NEJM',L:'AASLD 2023',H:'WHO 2024 · Hb 分级指南'})[t.id]||r.source]]
 if(['G02','regional_mets_cn'].includes(t.id))links.push(['https://files.sciconf.cn/master/50/33230/202501/20250120111901_47273.pdf','中国糖尿病防治指南（2024 版）PDF'])
 if(t.id==='K')links.push([rules.find(x=>x.id==='K03').url,'NKF 分级'])
 const alt={W01:37008163,E02:36370077,D01:36925135,D02:36925135,D03:36925135,regional_lipid_cn:36925135,regional_lipid_eu:27235445,K02:34554658,G01:41358893,K04:26757465,I03:37351850,L02:35899384,regional_cvd_ap:39217477,regional_cvd_eu:34120177,regional_mets_joint:19805654,regional_lipid_jp:38123343,regional_mets_jp:38123343}
 if(alt[t.id])links.push([pm(alt[t.id]),'PubMed 摘要'])
 for(const u of t.variant?.links||[])if(!u.includes('/bitstreams/'))links.push([u,'补充依据 '+links.length])
 return links.map(([u,n])=>refLink(u,n)).join('　')
}
function buildCatalog(){
 tests=inputCatalog()
 const context=batchContextSpec()
 const describe=t=>{
  const lab=t.labs.map(k=>terms[k]+' ('+fields.find(f=>f[0]===k)[2]+')').join(t.any?' 或 ':'、')
  const extra=t.context.map(k=>context[k]?.[0]||k).join('、')
  const limits=(t.bounds||[]).map(k=>terms[k.slice(2)]+(k.startsWith('hi')?' 上限':' 下限')).join(t.any?' 或 ':'、')
  return (t.id==='G02'||t.gate==='regionalMets'?'<p>可补充 OGTT 2h（mmol/L），按所选版本使用。</p>':'')+'<p><b>检验项目</b>　'+lab+'</p>'+(extra?'<p><b>补充资料</b>　'+extra+'</p>':'')+
   (limits?'<p><b>本院区间</b>　'+limits+'</p>':'')+(t.parent?'<p>关联专项　'+names[t.parent]+' · '+labels[t.parent]+'</p>':'')+
   (t.condition?'<p>适用条件　'+t.condition+'</p>':'')
 }
 $('guideList').innerHTML=tests.map(t=>'<details class="guideItem"><summary>'+t.title+' <span class="pill">'+t.kind+'</span></summary>'+describe(t)+'</details>').join('')
 $('searchGuide').oninput=()=>{
  const q=$('searchGuide').value.trim().toLowerCase()
  let count=0
  all('.guideItem').forEach((el,i)=>{
   const index=[tests[i].id,el.textContent,...tests[i].labs.map(k=>fields.find(f=>f[0]===k)[1])].join(' ')
   el.hidden=!index.toLowerCase().includes(q)
   if(!el.hidden)count++
  })
  $('guideCount').textContent=count?'匹配 '+count+' 项 · 点击名称查看输入要求。单位按系统标准列出。':'没有匹配项，请尝试检验缩写或检测名称。'
 }
 $('searchGuide').oninput()
 $('openGuide').onclick=()=>{page('inputGuide');$('crumb').textContent='检测所需数据';$('banner').hidden=true}
 $('refs').innerHTML='<p>点击来源在新窗口阅读。部分出版平台需要登录或浏览器验证。研究条目仍待临床审核。</p>'+
 ['专项','联合分析','地区研究'].map(kind=>card(kind,tests.filter(t=>t.kind===kind).map(t=>
 '<div class="insight"><b>'+t.title+'</b>'+(rules.find(r=>r.id===t.id)?.grade?' <span class="pill">候选 '+rules.find(r=>r.id===t.id).grade+'</span>':'')+'<p>'+(keyPoints[t.id]||t.variant.endpoint)+'</p>'+
 (t.id==='I'?'<p lang="en">'+safeText(ifxPaper.title)+'</p>':'')+(sources[t.id]?'<p>'+sources[t.id]+'</p>':'')+references(t)+'<details><summary>查看输入与适用条件</summary>'+describe(t)+'</details></div>').join(''))).join('')+
 '<div id="coverageIndex"></div><details id="otherRules" class="card"><summary>其它规则 · 项目自定</summary><h3>研究地区对照</h3>'+regionLegend()+'<p>以长期生活地区对照研究背景。P1 不代表本地验证，P3 不表示预测无效。地区不替代族裔，不改变模型概率。</p><h3>常规检验与提示颜色</h3><p>按检验机构区间标记高低。颜色用于阅读提示，不能代替危急值标准。IFX 分布偏离、输入核对和稳定性提示属于项目扩展。</p></details>'
}
