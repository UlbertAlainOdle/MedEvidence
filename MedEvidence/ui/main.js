const $=id=>document.getElementById(id), all=q=>[...document.querySelectorAll(q)]
const names={I:'IFX 疗效预测',K:'肾小球滤过率（eGFR）',L:'肝纤维化初筛（FIB-4）',H:'贫血分级（Hb）'}
const terms={M0:'MONO#',Lyn0:'LYM#',PLT0:'PLT',HB0:'Hb',ESR0:'ESR',CRP0:'CRP',GGT0:'GGT',IBIL0:'IBIL',DBIL0:'DBIL',ALB0:'ALB',Ca0:'Ca',Cr0:'SCr',UA0:'UA',ast:'AST',alt:'ALT'}
function clinical(text){
 const aliases=[...fields.filter(row=>row[5]).map(([k,n])=>[n,terms[k]]),['肛周皮赘','Perianal skin tags'],['白蛋白与炎症组合指数','NI_Index'],['尿酸与肌酐比值','UA_Cr']]
 return aliases.reverse().reduce((t,[src,dst])=>t.replaceAll(src,dst),text)
}
const patientNames={I:'IFX 疗效预测',K:'肾小球滤过率',L:'肝纤维化初筛',H:'血红蛋白分级'}
const sources={
 I:ifxPaper.citation+' · 表 2 与图 3C · DOI '+ifxPaper.doi+'｜候选 B。三中心 192 例，外部 60 例。AUC 0.800，ACC 78.3%，Brier 0.1344。仅适用于既往未用生物制剂的克罗恩病患者。模型本身不含年龄，工作台对超出 11–59 岁的输入暂缓。',
 K:'CKD-EPI 2021 · Inker 等，NEJM，PMID 34554658｜候选 A。按血清肌酐、年龄及性别估算，分级依据 NKF 的 GFR 分类。成人适用，18–25 岁另需复核青年公式。',
 L:'AASLD 2023 · PMID 36727674，图 2｜候选 B。本版限 35–65 岁、非急性期的脂肪性肝病评估。FIB-4 = 年龄 × AST ÷ (PLT × √ALT)。',
 H:'WHO 2024 · Hb 指南表 3–5｜候选 A。限 15–65 岁非孕、不吸烟、居住海拔低于 500 m 且未调整的 Hb。女性低于 120、男性低于 130 g/L 进入分级。'}
const labels={I:'确诊克罗恩病，无严重合并症，既往未使用生物制剂，本次为首次 IFX 诱导治疗前第 0 周',K:'血清肌酐检测已标准化且处于稳态，非孕期、非透析、无明显肌肉量异常',L:'医生确认符合脂肪性肝病 评估路径且非急性疾病期',H:'非孕或不适用、不吸烟、Hb 未经海拔或吸烟调整'}
const flags={I:'ifx',K:'renal',H:'hb',L:'liver'}
const choice=(k,t,vals)=>'<label>'+t+'<select id="'+k+'"><option value="">待确认</option>'+Object.entries(vals).map(([v,s])=>'<option value="'+v+'">'+s+'</option>').join('')+'</select></label>'
const card=(h,b)=>'<div class="card"><h2>'+h+'</h2>'+b+'</div>'
let rules,fields,need,result,snapshot,example=false,revision=0,review=false
const mods=()=>all('#options input:checked').map(e=>e.value)
const researchNotice=$('banner').textContent
let entryNotice=researchNotice
function setEntryNotice(text){
 entryNotice=text
 if(!$('entry').hidden)$('banner').textContent=text
}
function page(id){
 if(!$(id))return
 if(id==='assistant')openLanguage()
 else if(!$('assistant').hidden)clearLanguage(true)
 if(id!=='history'&&typeof lockHistory==='function')lockHistory()
 if(id==='history'&&typeof renderHistory==='function')renderHistory()
 $('banner').hidden=['study','sources','scan'].includes(id)
 $('banner').textContent=id==='entry'?entryNotice:researchNotice
 if(['analysis','report'].includes(id)&&!result)$(id).innerHTML=card('暂无有效结果','请先完成录入和分析。修改输入后需重新计算。')
 all('section').forEach(e=>e.hidden=e.id!==id)
 all('nav button').forEach(b=>{b.classList.toggle('active',b.dataset.page===id);if(b.dataset.page===id)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');if(b.dataset.page===id)$('crumb').textContent=b.textContent})
 window.scrollTo(0,0)
}
const baseGroups={M0:'血常规',Lyn0:'血常规',PLT0:'血常规',HB0:'血常规',ESR0:'炎症',CRP0:'炎症',Cr0:'肾功能与电解质',UA0:'肾功能与电解质',Ca0:'肾功能与电解质'}
let group='专项所需'
const present=k=>$(k).value!==''
function filterLabs(){
 const q=$('findLab').value.trim().toLowerCase()
 const keys=new Set([...mods().flatMap(m=>need[m]),...planned().flatMap(r=>r.keys)])
 let n=0,filled=0
 for(const [k,name,u,,category] of fields){
  const visible=q?[name,terms[k],k].join(' ').toLowerCase().includes(q):
   group==='全部'||(group==='专项所需'?keys.has(k):group==='已填'?present(k):group===category)
  $(k).closest('[data-key]').hidden=!visible
  if(visible)n++
  if(present(k))filled++
 }
 for(const b of all('#groups button'))b.classList.toggle('activeBtn',!q&&b.dataset.group===group)
 $('shown').textContent='当前显示 '+n+' / '+fields.length+' 项 · 已录入 '+filled+' 项（切换分组保留已填值）'
}
function chooseGroup(g){
 group=g;$('findLab').value='';filterLabs()
}
const riskLabels={sbp:'SBP · mmHg',dbp:'DBP · mmHg',waist:'WC 腰围 · cm',uacr:'尿 UACR · mg/g',ogtt:'OGTT 2h · mmol/L（可选）',bpRx:'高血压正接受降压治疗',smoke:'当前吸烟',dm:'糖尿病史'}
let regionReview=[]
let regionalSpec
const regionalKeys=['tgRx','hdlRx','proteinuria','exercise','lipidFasting','ldlMethod','waistStandard']
const regionalGates=['regionalCvd','regionalHisayama','regionalMets','regionalLipids']
const riskKeys=Object.keys(riskLabels)
const adultKeys=['ast','PLT0','neu','eos','tbil','ALB0','na','urea','apob','hscrp','pot','mg','phos','glu','a1c','tc','hdl','ldl','tg','b12']
function matches(){
 let count=0
 for(const r of rules){
  const box=$('row'+r.id), missing=r.keys.filter(k=>!present(k))
  const chosen=$('plan'+r.id).checked||(r.gate?$('gate'+r.id).checked:!missing.length)
  box.hidden=removedPlans.has(r.id)||(!chosen&&missing.length===r.keys.length)
  $('include'+r.id).textContent=chosen?'移除':'＋ 加入'
  $('include'+r.id).setAttribute('aria-pressed',String(chosen))
  if(!box.hidden)count++
  const reasons=[]
  if(missing.length&&(!r.any_input||missing.length===r.keys.length))reasons.push((r.any_input?'任选一项 ':'待补 ')+missing.map(k=>terms[k]).join('、'))
  if(['C01','L02'].includes(r.id)&&(!$('showrange').checked||r.keys.some(k=>!present('hi'+k))))reasons.push('需两项参考上限')
  if(['I03','H02','H03','H04'].includes(r.id)&&!mods().includes('H')) reasons.push('需选贫血专项')
  if(r.extra.length){
    const absent=r.extra.filter(k=>!present(k))
    if(absent.length)reasons.push('补充资料待填 '+absent.map(k=>riskLabels[k]).join('、'))
    if(!present('sex')||+$('age').value<18)reasons.push('需成人年龄和性别')
    if(r.id==='V01'&&(+$('age').value<30||+$('age').value>74))reasons.push('限 30–74 岁')
    if($('gateE02').checked)reasons.push('需稳定期')
  }
  if(r.id==='V01'&&present('tc')&&present('hdl')&&!(+$('tc').value>=1&&+$('tc').value<=15&&+$('hdl').value>=.2&&+$('hdl').value<=5&&+$('hdl').value<+$('tc').value))reasons.push('请复核 TC、HDL-C 及 mmol/L 单位')
  if(r.id==='K04'&&regionReview.includes($('careRegion').value))reasons.push('需复核 KFRE 校准版本，当前地区无法自动匹配')
  if(r.id==='K04'&&!present('careRegion'))reasons.push('请在心肾代谢补充资料中确认肾病管理地区，不能默认选择校准版本')
  if(r.id==='K04'&&($('gateD02').checked||$('gateD03').checked))reasons.push('请先核对已选血脂风险分层')
  if(['D02','D03'].includes(r.id)&&$('gateK04').checked)reasons.push('已选 CKD G3–G5 评估，需复核风险分层')
  if(r.id==='G01'&&present('dm')&&$('dm').value!=='no')reasons.push('已确诊糖尿病')
  if(r.id==='E02'&&rules.some(x=>x.extra.length&&$('gate'+x.id).checked))reasons.push('与稳定期场景冲突')
  if(['K02','K03','K04'].includes(r.id)&&!mods().includes('K'))reasons.push('需选肾功能专项')
  if(['G01','D02','B01','W01','W02','L03','D03','E02','N01','L04','L05'].includes(r.id)&&Number($('age').value)<18)reasons.push('需填写成人年龄')
  if(r.id==='W01'&&(!$('showrange').checked||!(+$('loneu').value>=1.5&&+$('loneu').value<=1.8)))reasons.push('需 NEUT# 本地下限 1.5–1.8')
  if(r.id==='N01'&&(!$('showrange').checked||!r.keys.some(k=>present(k)&&+$('lo'+k).value>0)))reasons.push('需至少一项本地下限')
  const requiredHigh={H03:['rdw'],H04:['ldh','IBIL0','ret']}[r.id]
  if(requiredHigh&&(!$('showrange').checked||requiredHigh.some(k=>!present('hi'+k))))reasons.push('需本地上限 '+requiredHigh.map(k=>terms[k]).join('、'))
  if(r.id==='L04'&&!present('sex'))reasons.push('需填写性别')
  if(r.id==='L05'&&(!$('showrange').checked||!(+$('hiast').value>0)))reasons.push('需 AST 本地参考上限')
  const opposite={L04:'L03',L03:'L04',D02:'D03',D03:'D02',G01:'E02',E02:'G01'}[r.id]
  if(opposite&&$('gate'+opposite).checked)reasons.push('与已选场景冲突')
  if(r.gate){
    $('gate'+r.id).disabled=!!reasons.length
    if(reasons.length)$('gate'+r.id).checked=false
  }
  $('hint'+r.id).textContent=reasons.join(' · ')||(r.gate?'确认后评估':'自动核对')
  $('hint'+r.id).hidden=(!chosen&&missing.length>0)||(!reasons.length&&!!r.gate)
  box.querySelector('.cite').hidden=!chosen
  if(r.gate)$('gate'+r.id).parentElement.hidden=!!reasons.length
 }
 $('matchEmpty').hidden=count>0
}
function refresh(){
 if(typeof clearLanguage==='function')clearLanguage(true)
 result=null;revision++;review=false;$('warning').innerHTML=''
 delete $('report').dataset.printState
 $('report').innerHTML=$('analysis').innerHTML=''
 const a=mods(),selected=planned()
 const keys=[...new Set([...a.flatMap(m=>need[m]),...selected.flatMap(planContext)])]
 if(regionalGates.some(k=>$(k)?.checked))for(const k of ['age','sex'])if(!keys.includes(k))keys.push(k)
 if(riskKeys.some(present)||['tc','hdl','tg','glu'].some(present))for(const k of ['age','sex'])if(!keys.includes(k))keys.push(k)
 if(adultKeys.some(present)&&!keys.includes('age'))keys.push('age')
 if(['ALB0','PLT0','tbil'].every(present)&&!keys.includes('sex'))keys.push('sex')
 $('conditions').hidden=!a.length&&!keys.includes('age')
 if(!a.length&&!selected.length&&group==='专项所需')group='血常规'
 $('groups').firstElementChild.hidden=!a.length&&!selected.length
 filterLabs()
 for(const e of all('#context label,#checks label')) e.hidden=!keys.includes(e.dataset.key||e.querySelector('input,select').id)
 $('rangeTools').hidden=!$('showrange').checked
 for(const e of all('.range')) e.hidden=!$('showrange').checked
 for(const e of all('#labs input[type=number]'))e.disabled=e.closest('.range')!==null&&!$('showrange').checked
 const ok=k=>$(k).value!==''&&$(k).value!=='no'
 for(const e of all('#context input,#context select,#checks select')) e.disabled=!!e.closest('[hidden]')
 let gaps=keys.filter(k=>!ok(k))
 $('count').innerHTML='<strong>'+(keys.length-gaps.length)+'</strong> / '+keys.length+' 项已填或确认'
 $('count').nextElementSibling.value=keys.length?1-gaps.length/keys.length:0
 $('ready').innerHTML=a.map(m=>'<div class="line">'+names[m]+'<span class="pill">'+(need[m].every(ok)?'已填写':'待核对')+'</span></div>').join('')
 $('gaps').textContent=gaps.length?'仍需核对 '+gaps.length+' 项':''
 matches()
 renderPlan(selected)
 const filled=fields.filter(([k])=>present(k))
 const ranged=filled.filter(([k])=>$('showrange').checked&&(present('lo'+k)||present('hi'+k)))
 $('ready').insertAdjacentHTML('afterbegin','<div class="line">常规检验<span class="pill">'+filled.length+' 项 · '+ranged.length+' 项有区间</span></div>')
 if(!a.length){
  $('count').innerHTML='<strong>'+filled.length+'</strong> 项已录入'
  $('count').nextElementSibling.value=filled.length?ranged.length/filled.length:0
  $('gaps').textContent=''
 }
 $('run').disabled=!$('confirm').checked||(!a.length&&!filled.length)
}
function payload(){
 const modules=mods(),data={},ranges={},units={}
 for(const k of new Set([...modules.flatMap(m=>need[m]),...fields.map(row=>row[0]),...riskKeys,...regionalKeys,'careRegion','homeRegion',...['age','sex'].filter(k=>!$(k).disabled)])){
  let e=$(k)
  if(e.value!=='')data[k]=e.type==='number'?Number(e.value):e.value
  if((k==='careRegion'||k==='homeRegion')&&e.value==='cn')data[k]=$(k+'Area').value||'cn'
  if(k in data&&$('lo'+k))units[k]=$('unit'+k)?.value??fields.find(row=>row[0]===k)[2]
  if(k in data&&$('showrange').checked&&$('lo'+k)){
   let pair=['lo','hi'].map(t=>$(t+k).value)
   if(pair.some(Boolean))ranges[k]=pair.map(v=>v===''?null:Number(v))
  }
 }
 for(const k of regionalGates)if($(k).checked)data[k]='yes'
 return {excluded:[...removedPlans],modules:modules.length?modules:["R"],data,ranges,units,checked:rules.filter(r=>r.gate&&$('gate'+r.id).checked).map(r=>r.id),confirmed:$('confirm').checked,reviewed:review}
}
const pct=x=>(x*100).toFixed(1)+'%'
const level={low:'低风险分支',secondary:'建议二级评估',review_high:'较高风险，需复核',severe:'重度贫血范围',moderate:'中度贫血范围',mild:'轻度贫血范围',not_below_cutoff:'未低于该标准切点'}
function renalValue(value){
 const border=[15,30,45,60,90].find(t=>value<t&&Number(value.toFixed(1))===t)
 return border?'&lt;'+border:value.toFixed(1)
}
function renalText([value,flag,code,meaning],patient){
 const shown=renalValue(value)
 const advice=code==='G1'||code==='G2'?
  (patient?'单凭这个数值不能判断是否有慢性肾病，还要结合尿检和以往结果。':'无其他肾损伤证据时，G1 或 G2 不满足慢性肾病诊断条件。建议结合尿白蛋白/肌酐比值及既往结果。'):
  (['G4','G5'].includes(code)?'请尽快由医生评估。':'请与医生核对既往检查。')+'单次结果不能区分急性变化和慢性异常。'
 return '<strong>'+shown+'</strong> mL/min/1.73 m²　<b class="'+(code==='G1'?'':'warn')+'">'+code+' · '+(patient?'肾脏过滤能力':'')+meaning+'</b><p>'+advice+(flag==='review_young_adult'?'18–25 岁还需复核青年公式适用性。':'')+'</p>'
}
function regionLabel(item){
 return (/^P[123U]$/.test(item.level)?item.level+' · ':'')+item.label
}
function regionLegend(){
 return '<div class="regionLegend"><em class="regionTag popP1">P1 · 同国（同区或跨区）</em><em class="regionTag popP2">P2 · 同洲跨国</em><em class="regionTag popP3">P3 · 跨洲</em><em class="regionTag popPU">PU · 地区待核实</em></div>'
}
function populationNote(k,patient){
 const item=result.population.items[k]
 if(!item)return ''
 if(patient)return '<p>'+item.patient+'</p>'
 return '<div class="popnote"><span class="pill pop'+item.level+'">'+item.level+' · '+item.label+'</span> '+item.reason+'</div>'
}
function overview(patient,entered,assessed){
 const {results:r,blocked,clips=[],notes,problems,combined,pending}=result
 const rows=[]
 const tag=k=>{
  const a=result.population.items[k]
  return patient||!a?'':' <em class="regionTag pop'+a.level+'">'+regionLabel(a)+'</em>'
 }
 const renalTone=code=>['G4','G5'].includes(code)?'marked':code.startsWith('G3')?'attention':code==='G1'?'favorable':''
 const add=(title,value,detail,tone='')=>rows.push('<div class="'+tone+'"><small>'+title+'</small><b>'+value+'</b><span>'+detail+'</span></div>')
 if(r.I&&!(patient&&clips.length)){
  const label=patient?(r.I.positive?'模型估计较有可能愈合':'模型估计愈合可能性较低'):(r.I.positive?'达到':'低于')+'主模型分类阈值 57%'
  add('IFX · 52 周黏膜愈合概率',pct(r.I.prob),label+(clips.length?' · 已截断':'')+tag('I'),r.I.positive&&!clips.length?'favorable':'attention')
 }
 const dual=combined.find(i=>i.id==='K02')?.gfr
 const gfrUnit=' mL/min/1.73 m²'
 if(r.K)add(patient?'肾脏过滤能力 · 肌酐':'eGFRcr · '+r.K[2],r.K[3],renalValue(r.K[0])+gfrUnit,renalTone(r.K[2]))
 if(dual)add(patient?'肾脏过滤能力 · 肌酐和胱抑素 C':'eGFRcr-cys · '+dual.code,dual.label,dual.value+gfrUnit,renalTone(dual.code))
 if(r.H)add(patient?'血红蛋白':'Hb · WHO',level[r.H],(result.converted.HB0??snapshot.data.HB0)+' g/L',r.H==='severe'?'marked':r.H==='not_below_cutoff'?'favorable':'attention')
 if(r.L)add('FIB-4',level[r.L[1]],'肝纤维化初筛',r.L[1]==='low'?'favorable':'attention')
 for(const item of combined.filter(i=>i.metric)){
  if(item.id==='V01'){
   add(item.band,item.value,patient?'根据美国人群数据估算，需由医生解读':'Framingham · '+item.context+tag(item.id))
   continue
  }
  const title=patient?(item.plain||(item.id==='L04'?'未来肝癌风险':'肝脏纤维化筛查')):item.metric+' · '+item.value
  const group=patient&&item.id==='L05'?(item.band.startsWith('未')?'未超过筛查界限':'需要进一步检查'):item.band
  let tone=''
  if(item.id==='K03')tone=item.value.endsWith('A3')?'marked':item.value.endsWith('A2')?'attention':'favorable'
  if(item.id==='G02')tone=item.band.startsWith('未达到')?'favorable':'attention'
  if(item.id==='L04')tone=item.band.startsWith('低')?'favorable':'attention'
  if(item.id==='L05')tone=item.band.startsWith('超过')?'attention':'favorable'
  add(title,patient&&item.plain?item.value+' · '+group:group,patient?'需结合医生评估':item.context+tag(item.id),tone)
 }
 if(!rows.length&&combined.length)add('联合分析',combined.length+' 项',combined.slice(0,2).map(i=>rules.find(r=>r.id===i.id).title).join('、'))
 const gaps=Object.keys(blocked).length+pending.length+(patient&&r.I&&clips.length?1:0)
 const attention=[]
 if(problems.length)attention.push('原单需复核 '+problems.length+' 处')
 if(dual&&r.K&&r.K[2]!==dual.code)attention.push(patient?'两种肾功能估算分级不同，请让医生结合既往结果和尿检复核。':'肾功能估算分级不一致（'+r.K[2]+' / '+dual.code+'），请结合既往结果与尿检复核，不取平均。')
 if(combined.some(i=>i.id==='G01'&&i.discordant))attention.push(patient?'空腹血糖与糖化血红蛋白的分层不同，请医生复核。':'GLU 与 HbA1c 分层不一致，需复核。')
 if(gaps)attention.push(gaps+' 项未出具结论')
 if(entered>assessed)attention.push((entered-assessed)+' 项缺少参考区间')
 const cues=[]
 for(const item of combined){
  if(item.id==='I03')cues.push(['attention',patient?item.patient:'IBD 贫血 · Ferritin '+snapshot.data.ferr+' µg/L，TSAT '+snapshot.data.tsat+'%。'+item.summary])
  if(['W01','W02'].includes(item.id)){
   const neut=item.id==='W01'
   const name=neut?'中性粒细胞减少':'嗜酸性粒细胞增多'
   cues.push([item.severity==='重度'?'marked':'attention',item.severity+name+(patient?'':' · '+(neut?'ANC '+snapshot.data.neu:'EO# '+snapshot.data.eos)+' ×10⁹/L')])
  }
 }
 const head=problems.length?'请先核对检验数据':patient?'本次检查重点':'本次评估摘要'
 return '<div class="brief"><div class="row"><h2>'+head+'</h2><span>有参考范围 '+assessed+' / '+entered+' 项</span></div>'+
 (attention.length?'<p class="warn">'+attention.join('　·　')+'</p>':'')+
 (!patient&&Object.values(result.population.items).some(a=>/^P[123U]$/.test(a.level))?'<small>P 仅表示地理差异，不代表疾病风险或预测准确率。</small>':'')+
 (rows.length?'<div class="metrics">'+rows.join('')+'</div>':'')+
 (cues.length?'<div class="summaryCues"><b>联合分析提示</b>'+cues.map(([tone,text])=>'<div class="'+tone+'">'+text+'</div>').join('')+'</div>':'')+
 (!rows.length&&!notes.length&&!problems.length?'<p>本次没有可展示的专项结论。未提供参考范围的项目无法判断高低。</p>':'')+'</div>'
}
function safeText(value){return String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function regionalReport(items,patient){
 const status={ok:'已计算',pending:'待确认',missing:'缺资料',invalid:'需复核',ineligible:'不适用',unsupported:'暂无可核验版本',partial:'部分完成'}
 function details(r){
  const v=r.values||{},entries=Object.entries(v.criteria||v.labels||v.points||{})
  const source=r.url&&r.url.startsWith('https://')?'<a href="'+safeText(r.url)+'" target="_blank" rel="noopener noreferrer">'+safeText(r.source)+'</a>':safeText(r.source)
  const more=Array.isArray(r.links)?r.links.filter(u=>u.startsWith('https://')).map((u,i)=>'<a href="'+safeText(u)+'" target="_blank" rel="noopener noreferrer">补充依据 '+(i+1)+'</a>').join('　'):''
  return '<div class="cite">'+source+' · '+safeText(r.endpoint)+'　'+more+'</div><p>'+safeText(r.conditions)+'</p>'+
    entries.map(([k,x])=>'<div class="line"><b>'+safeText(k)+'</b><span>'+safeText(x===true?'达到':x===false?'未达到':x===null?'待核实':x)+'</span></div>').join('')+
    '<details><summary>计算明细及版本信息</summary><pre class="regionalValues">'+safeText(JSON.stringify(v,null,2))+'</pre></details>'
 }
 return items.map(r=>card(safeText(r.title)+' · '+safeText(status[r.status]||r.status),'<p>'+safeText(r.summary)+'</p>'+(patient?'':details(r)))).join('')
}
function reportMeta(patient=false){
 return (example?'合成示例 · ':'')+snapshot.date+(snapshot.sampleDate?'　·　采样 '+safeText(snapshot.sampleDate):'')+'　·　MedEvidence '+workspaceVersion+'　·　'+(snapshot.signoff?'科研复核已记录（非正式签署） · '+safeText(snapshot.signoff.at)+(patient?'':' · '+safeText(snapshot.signoff.by)):'科研草稿 · 未复核')
}
function contents(patient=false,print=false,compact=false){
 const {results:r,blocked,clips=[],notes}=result
 let html='<p class="reportMeta">'+reportMeta(patient)+'</p>'
 const entered=fields.filter(([k])=>k in snapshot.data)
 const assessed=Object.keys(snapshot.ranges).length
 html+=overview(patient,entered.length,assessed)
 if(result.regional?.length)html+=regionalReport(result.regional,patient)
 const pop=result.population
 if(!patient&&Object.keys(pop.items).length)html+='<p>长期生活地区　'+pop.home+(pop.items.K04?'　｜　KFRE 管理地区　'+pop.care:'')+'　｜　地理差异不代表预测误差。</p>'
 const rangeText=k=>{
  const pair=snapshot.ranges[k]
  if(!pair)return '未提供区间'
  return pair[0]===null?'≤ '+pair[1]:pair[1]===null?'≥ '+pair[0]:pair.join(' – ')
 }
 if(result.problems.length)html+=card('需要核对原始检验单',patient?'部分检验数值之间不一致，请医生核对原单。'+(result.review_fields.includes('tsat')?'铁代谢结果相互矛盾，暂不判断是否缺铁。':''):'<div class="warn">'+result.problems.join('<br>')+'</div><p>数据复核提示不代表疾病结论。</p>')
 const flagsById=Object.fromEntries(notes)
 function labTable(keys,raw=false){
  if(!keys.length)return ''
  const rows=keys.map(k=>{
   const [,name,unit]=fields.find(row=>row[0]===k)
   const status=flagsById[k]||(snapshot.ranges[k]?'范围内':'未判断')
   const converted=raw&&k in result.converted?' → '+result.converted[k]+' '+unit:''
   return '<tr><th scope="row">'+(patient?name:terms[k])+'</th><td>'+snapshot.data[k]+'</td><td>'+snapshot.units[k]+converted+'</td><td>'+rangeText(k)+'</td><td><span class="'+(flagsById[k]?'labFlag':'')+'">'+status+'</span></td></tr>'
  }).join('')
  return '<table class="labReport"><thead><tr><th>项目</th><th>结果</th><th>单位</th><th>参考范围</th><th>判读</th></tr></thead><tbody>'+rows+'</tbody></table>'
 }
 if(entered.length){
  const flagged=labTable(notes.map(([k])=>k))
  html+=card('常规检验 · '+entered.length+' 项','<p>超出所填范围 '+notes.length+' 项　范围内 '+(assessed-notes.length)+' 项　未提供区间 '+(entered.length-assessed)+' 项</p>'+flagged+
   '<p>依据本次录入的检验单参考范围。专项分层另按所列研究或指南判读。</p>')
 }
 if(compact&&!patient){
  if(r.I)html+=ifxAlert()+'<p>IFX 主模型估计第 52 周黏膜愈合概率。结果仅供科研，不能单独据此决定用药。研究依据见 Chen AF 等，World J Gastroenterol. 2027，33(6)，124353。</p>'
  const gaps=[...Object.entries(blocked).map(([k,why])=>names[k]+' · '+why),...result.pending.map(k=>paperName(k)+' · '+statusFor(k).why)]
  if(gaps.length)html+=card('未出具结果',gaps.map(x=>'<div>'+safeText(x)+'</div>').join(''))
  const details=result.combined.filter(i=>!i.metric&&!['I03','W01','W02'].includes(i.id))
  if(details.length)html+=card('其他联合分析',details.map(i=>'<p><b>'+safeText(paperName(i.id))+'</b>　'+safeText(i.doctor)+'</p>').join(''))
  return html+'<p>科研摘要 · 计算明细、原始输入、证据与适用限制见完整医生版。</p>'
 }
 if(patient&&Object.keys(blocked).length)html+=card('尚未评估',Object.keys(blocked).map(m=>patientNames[m]).join('、')+' 暂无可用结果，请核对资料和适用条件。')
 if(!patient)html+=Object.keys(blocked).map(k=>studyPanel(k,'',k==='I'?ifxSections(null):'')).join('')
 for(const m of snapshot.modules){
  if(!(m in r))continue
  const v=r[m]
  let body='',appendix=''
  if(m==='I'){
   if(patient&&clips.length){html+=card(patientNames.I,'部分指标超过模型常见范围，请与医生核对。已隐藏预测。');continue}
   body='<strong>'+pct(v.prob)+'</strong>　'+(patient?'治疗后第 52 周黏膜愈合模型概率':'第 52 周黏膜愈合预测概率')
   if(patient){
    body+='<p>黏膜愈合指肠镜下没有发现黏膜溃疡。这是根据研究人群估算的结果，不能保证个人疗效。</p>'
    body+='<p>对本次估算影响较大的因素包括'+v.parts.slice(0,3).map(([n,x])=>n.replaceAll(' × ','和')+'（使估算'+(x>0?'升高':'降低')+'）').join('、')+'。这些是模型学到的关联，不能说明主动改变某项指标就会改变疗效。</p>'
   }else{
    body+='<p>主模型复现（对应论文表 2） · '+(v.positive?'预测愈合':'预测未愈合')+'，分类阈值为 57%，距阈值 '+(100*Math.abs(v.prob-.57)).toFixed(2)+' 个百分点。该距离不代表预测正确率。本地直接使用模型输出，未另加概率校准映射。</p><div class="tile"><b>论文图 3C · '+(v.high?'高':'低')+'预测应答组</b><p>分层脚本单独拟合，分层模型输出为 '+pct(v.strat)+'，本地分组阈值约为 71.54%。</p>外部验证中，该组实际愈合率为 '+(v.high?'92.1%（35/38）':'54.5%（12/22）')+'。该比例仅描述研究人群。</div>'
    appendix=ifxSections(v)
   }
  }
  if(m==='K')body=renalText(v,patient)
  if(m==='L')body='<strong>'+v[0].toFixed(3)+'</strong>　'+level[v[1]]+'<p>根据年龄、肝酶与血小板计算。按未舍入数值分组，不能单独确定肝纤维化程度。</p>'
  if(m==='H')body='<strong>'+(result.converted.HB0??snapshot.data.HB0)+'</strong> g/L　'+level[v]+'<p>按 WHO 血红蛋白标准分级，单项结果不能确定病因。</p>'
  html+=patient?card(patientNames[m],body+populationNote(m,true)):studyPanel(m,body,appendix)
 }
 for(const item of result.combined){
  const rule=rules.find(r=>r.id===item.id)
  if(patient){
   const title=item.plain||({L04:'未来肝癌风险分组',L05:'肝脏纤维化筛查'})[item.id]||rule.title
   html+=card(title,item.patient+populationNote(item.id,true))
  }else{
   const score=item.metric?'<strong>'+item.value+'</strong>　<b>'+item.band+'</b>':''
   const formula=item.formula?'<div class="formula">'+item.formula+'</div>':''
   html+=studyPanel(item.id,score+'<p>'+item.doctor+'</p>',formula?'<div class="studyappendix"><b>计算明细</b>'+formula+'</div>':'')
  }
 }
 if(!patient){
  html+=result.pending.map(k=>studyPanel(k,'')).join('')
  html+=notRun()
 }else if(result.pending.length){
  const descriptions={不适用:'这次情况不在该方法的使用范围内。',待复核:'请医生核对原始结果和检查条件。',未触发:'没有触发这项提示，仍需结合其他检查判断。',缺资料:'还需补充相关资料。',待确认:'还需医生确认是否适用。'}
  html+=card('部分评估未能完成',result.pending.map(k=>'<p><b>'+paperName(k)+'</b>　'+descriptions[statusFor(k).name]+'</p>').join(''))
 }
 if(!patient||snapshot.modules.includes('R')){
  if(!patient&&riskKeys.some(k=>k in snapshot.data)){
   const labels={yes:'是',no:'否',treated:'已确诊并治疗',untreated:'已确诊未治疗'}
   html+=card('心肾代谢 · 补充资料',riskKeys.filter(k=>k in snapshot.data).map(k=>'<div class="line">'+riskLabels[k]+'<b>'+(labels[snapshot.data[k]]??snapshot.data[k])+'</b></div>').join(''))
  }
  const rows=labTable(entered.map(([k])=>k),true)
  html+=card('原始输入与参考区间（按原单位）','<p>'+(snapshot.data.age?'年龄 '+snapshot.data.age:'')+'　'+({F:'女',M:'男'}[snapshot.data.sex]||'')+'　'+({0:'Perianal skin tags (−)',1:'Perianal skin tags (+)'}[snapshot.data.Perianal]||'')+'</p>'+rows+'<p>适用性仅核对基本条件，未评估个体正确率。未填写参考区间时不判断高低。</p>')
 }
 return html+'<p>仅供研究，请结合原始检查与医生讨论，勿自行停药或更换治疗。</p>'
}
// Batch uses the same report renderer, without replacing the active single-case state.
function renderBatchAssessment(input,answer,patient=false){
 const previous={snapshot,result,example}
 try{
  snapshot={...input,hints:{},date:new Date().toLocaleString()};result=answer;example=false
  return contents(patient)
 }finally{snapshot=previous.snapshot;result=previous.result;example=previous.example}
}
function report(patient=false,compact=false){
 $('report').dataset.printState=(example?'sample':'case')+(snapshot.signoff?'Reviewed':'Draft')
 $('report').innerHTML='<div class="tool"><button id="shortDoc">医生摘要</button><button id="doc">完整医生版</button><button id="pt">患者版预览</button><button id="print">打印 / 保存 PDF</button></div><h1>'+(patient?'我的检查解读':compact?'医生评估摘要':'研究评估报告')+'</h1>'+contents(patient,true,compact)
 reportNavigation(patient?'pt':compact?'shortDoc':'doc')
 $('shortDoc').onclick=()=>report(false,true)
 if(!patient&&!compact)reviewTools()
 const button=document.createElement('button')
 button.textContent=patient?'患者解读草稿':'沟通提纲'
 button.onclick=()=>{
  $('languageMode').value=patient?'large':'light'
  page('assistant')
 }
 $('report').querySelector('.tool').append(button)
 $('doc').onclick=()=>report();$('pt').onclick=()=>report(true);$('print').onclick=()=>window.print()
}
async function start(){
 const [fieldData,ruleData,regionData,regSpec]=await Promise.all(['/fields','/rules','/regions','/regional-spec'].map(path=>fetch(path).then(r=>r.json())))
 regionalSpec=regSpec
 if(typeof setBatchRegionDirectory==='function')setBatchRegionDirectory(regionData.groups)
 fields=fieldData;rules=ruleData
 for(const row of fields){
  if(row[3])terms[row[0]]=row[3]
  row[4]??=baseGroups[row[0]]||'肝胆与蛋白'
 }
 const tabs=['专项所需',...new Set(fields.map(row=>row[4])),'已填','全部']
 $('groups').innerHTML=tabs.map(g=>'<button type="button" data-group="'+g+'">'+g+'</button>').join('')
 for(const b of all('#groups button'))b.onclick=()=>chooseGroup(b.dataset.group)
 $('findLab').oninput=e=>{e.stopPropagation();filterLabs()}
 $('findLab').onkeydown=e=>{if(e.key==='Enter')e.preventDefault()}
 $('routine').onclick=()=>{
  for(const r of planned())removedPlans.add(r.id)
  all('#options input,#plans input,#match input').forEach(e=>e.checked=false)
  $('confirm').checked=false;chooseGroup('血常规');refresh()
 }
 need={I:['age','ifx','Perianal',...fields.filter(row=>row[5]).map(x=>x[0])],K:['age','sex','renal','Cr0'],L:['age','liver','PLT0','ast','alt'],H:['age','sex','hb','altitude','HB0']}
 $('options').innerHTML=Object.entries(names).map(([m,n])=>'<label><input type="checkbox" value="'+m+'" checked>'+n+'</label>').join('')
 regionReview=regionData.review
 const homePicker=regionPicker('populationFields','homeRegion','长期生活地区',regionData.groups)
 const carePicker=regionPicker('kidneyRegion','careRegion','KFRE 专用 · 长期肾病管理地区',regionData.groups)
 function resetExample(area=''){
  clearScan();$('case').reset();$('planPanel').open=false;example=true
  homePicker(area);carePicker(area)
 }
 const yesNo={yes:'是',no:'否'}
 $('riskFields').innerHTML=Object.entries({sbp:[50,280],dbp:[25,180],waist:[35,250],uacr:[.001,30000],ogtt:[.1,70]}).map(([k,[lo,hi]])=>'<label>'+riskLabels[k]+'<input id="'+k+'" type="number" min="'+lo+'" max="'+hi+'" step="any"></label>').join('')+choice('bpRx',riskLabels.bpRx,yesNo)+choice('smoke',riskLabels.smoke,yesNo)+choice('dm',riskLabels.dm,{no:'无',treated:'已确诊并治疗',untreated:'已确诊未治疗'})
 $('regionalFields').innerHTML=choice('tgRx','高 TG 药物治疗',yesNo)+choice('hdlRx','低 HDL-C 药物治疗',yesNo)+choice('lipidFasting','空腹采血（日本版 >10 h）',yesNo)+choice('ldlMethod','LDL-C 测定方法',{direct:'直接测定',calculated:'计算值'})+choice('waistStandard','核实适用的腰围人群标准',{us:'美国 102/88 cm',europid:'欧洲 94/80 cm',asian:'亚洲 90/80 cm'})+choice('proteinuria','尿蛋白试纸阳性（≥1+）',yesNo)+choice('exercise','规律运动',yesNo)
 const gateTitle={regionalCvd:'地区 CVD 风险',regionalHisayama:'日本久山町原始评分（独立终点）',regionalMets:'地区代谢综合征标准',regionalLipids:'地区血脂参考分层'}
 $('regionalGates').replaceChildren(...regionalGates.map(k=>{const label=document.createElement('label'),box=document.createElement('input');box.type='checkbox';box.id=k;label.className='check';label.append(box,document.createTextNode(gateTitle[k]+'：'+regionalSpec.gates[k]));return label}))
 $('riskFields').addEventListener('invalid',()=>$('riskPanel').open=true,true)
 $('context').innerHTML='<label>采样年龄 · 周岁<input type="number" id="age" min="1" max="120"></label>'+choice('sex','性别',{F:'女',M:'男'})+choice('Perianal','Perianal skin tags',{0:'无',1:'有'})+'<label>居住海拔 · m<input type="number" id="altitude" min="0" step="any"></label>'
 $('checks').innerHTML=Object.entries(flags).map(([m,k])=>choice(k,labels[m],{yes:'符合',no:'不符合'})).join('')
 $('labs').className='grid'
 const extra={Cr0:'mg/dL',HB0:'g/dL',ALB0:'g/dL',CRP0:'mg/dL'}
 const unitPicker=(k,u)=>extra[k]?'<select style="width:auto;padding:3px 7px" aria-label="'+terms[k]+' 原单位" id="unit'+k+'"><option>'+u+'</option><option>'+extra[k]+'</option></select>':u
 $('labs').innerHTML=fields.map(([k,n,u])=>'<div data-key="'+k+'"><label for="'+k+'" style="display:inline">'+terms[k]+'</label> · '+unitPicker(k,u)+'<input type="number" step="any" min="0" placeholder="'+terms[k]+'" id="'+k+'"><div class="range">'+['lo','hi'].map((t,i)=>'<input type="number" step="any" min="0" id="'+t+k+'" placeholder="'+(i?'上限':'下限')+'">').join('')+'</div></div>').join('')
 setupRangeTemplates()
 $('labs').addEventListener('invalid',e=>{if(e.target.closest('[data-key]').hidden)chooseGroup('全部')},true)
 $('match').innerHTML='<p id="matchEmpty">可先添加分析，再填写检验值。</p>'+rules.map(r=>'<div id="row'+r.id+'" class="insight"><div class="row"><b>'+r.title+'</b><button type="button" id="include'+r.id+'"></button></div><span class="pill" id="hint'+r.id+'"></span>'+(r.gate?'<label><input type="checkbox" id="gate'+r.id+'">'+r.gate+'</label>':'')+'<div class="cite">'+refLink(r.url,r.source)+'</div></div>').join('')
 buildCatalog()
 $('coverageIndex').innerHTML=card('71 项检验 · 专项覆盖索引','<p>按已接入的计算或条件提示列出。仅范围核对的项目不作疾病预测。</p><table class="coverageTable"><thead><tr><th>检验项目</th><th>检验类别</th><th>相关检测与核对</th></tr></thead><tbody>'+fields.map(([k,n,u,,g])=>{
  const tags=tests.filter(t=>t.labs.includes(k)).map(t=>t.title)
  if('wbc neu Lyn0 M0 eos bas neup lymp monp eosp basp'.split(' ').includes(k))tags.push('白细胞分类交叉核对')
  if('HB0 rbc hct mcv mch mchc'.split(' ').includes(k))tags.push('红细胞指数交叉核对')
  const lines=items=>items.map(text=>'<div>'+text+'</div>').join('')
  const extra=tags.length>2?'<details><summary>另有 '+(tags.length-2)+' 项</summary>'+lines(tags.slice(2))+'</details>':''
  return '<tr><th scope="row">'+terms[k]+'</th><td>'+g+'</td><td>'+(lines(tags.slice(0,2))||'仅参考区间 / 质控')+extra+'</td></tr>'
 }).join('')+'</tbody></table>')
 setupPlans()
 $('case').oninput=e=>{
  const el=e.target
  if(el.closest('#plans'))return
  if(el.id!=='confirm'){
   if(!regionalGates.includes(el.id))regionalGates.forEach(k=>$(k).checked=false)
   else if(el.checked){const old={regionalCvd:'V01',regionalMets:'G02',regionalLipids:'D02'}[el.id];if(old){$('gate'+old).checked=false;$('plan'+old).checked=false;removedPlans.add(old)}}
   $('confirm').checked=false
   if(!el.closest('#match'))all('#match input').forEach(x=>x.checked=false)
   else if(el.checked)$('plan'+el.id.slice(4)).checked=true
  }
  if(el.closest('#options')){
   if(!el.checked)for(const r of planned())if(planModule(r)===el.value){$('plan'+r.id).checked=false;removedPlans.add(r.id)}
   if(mods().length||planned().length)chooseGroup('专项所需')
  }
  refresh()
 }
 $('all').onclick=()=>{all('#options input').forEach(e=>e.checked=true);chooseGroup('专项所需');$('confirm').checked=false;refresh()}
 $('riskDemo').onclick=()=>{
  if(all('#case input[type=number]').some(e=>e.value)&&!confirm('用心肾代谢合成示例替换当前录入？'))return
  resetExample('cn_e')
  all('#options input').forEach(e=>e.checked=e.value==='K')
  Object.entries({age:60,sex:'M',renal:'yes',Cr0:176.8,uacr:460,sbp:142,dbp:86,waist:94,bpRx:'yes',smoke:'no',dm:'no',tc:5.4,hdl:1.1,tg:1.9,glu:6.3}).forEach(([k,v])=>$(k).value=v)
  $('riskPanel').open=true;chooseGroup('已填')
  setEntryNotice('合成病例 · 中国男性，确诊稳定慢性肾病，未透析或移植，无心血管病史，空腹采样。请确认四项联合分析条件。');refresh()
 }
 $('hepDemo').onclick=()=>{
  if(all('#case input[type=number]').some(e=>e.value)&&!confirm('用慢乙肝合成示例替换当前录入？'))return
  resetExample()
  all('#options input').forEach(e=>e.checked=false)
  Object.entries({age:52,sex:'M',PLT0:150,ALB0:40,tbil:10,ast:45,hiast:40}).forEach(([k,v])=>$(k).value=v)
  $('showrange').checked=true;chooseGroup('已填')
  setEntryNotice('合成慢乙肝病例 · 开始抗病毒治疗前，无肝癌史。请核对 aMAP 与 APRI 条件。');refresh()
 }
 $('bloodDemo').onclick=()=>{
  if(all('#case input[type=number]').some(e=>e.value)&&!confirm('用血常规合成示例替换当前录入？'))return
  resetExample()
  all('#options input').forEach(e=>e.checked=e.value==='H')
  const d={age:42,sex:'F',altitude:34,hb:'yes',HB0:100,rbc:3.5,hct:31.5,mch:28.6,mchc:317,mcv:90,rdw:18,hirdw:14.5,wbc:4,neu:.9,loneu:1.5,neup:22.5,eos:.7,eosp:17.5}
  Object.entries(d).forEach(([k,v])=>$(k).value=v)
  $('showrange').checked=true;chooseGroup('血常规')
  setEntryNotice('合成血常规 · 可在联合分析区确认两项白细胞分级条件');refresh()
 }
 $('demo').onclick=()=>{
  if(all('#case input[type=number]').some(e=>e.value)&&!confirm('用合成示例替换当前录入？'))return
  resetExample('cn_e')
  loadFullExample()
 }
 $('case').onsubmit=async e=>{
  e.preventDefault();const ver=revision; $('run').disabled=true
  try{
   if(present('sbp')&&present('dbp')&&+$('dbp').value>=+$('sbp').value){$('riskPanel').open=true;$('warning').textContent='DBP 必须低于 SBP，请复核血压。';return}
   const input=payload(),ans=await(await fetch('/evaluate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)})).json()
   if(ver!==revision)return
   if(ans.error){$('warning').textContent=ans.error;return}
   if(ans.clips?.length&&ans.blocked.I&&!review){
    $('warning').innerHTML='将被截断：'+ans.clips.map(clinical).join('、')+'。请复查原值和单位。<p><button type="button" id="verified">核对无误后重算</button></p>'
    $('verified').onclick=()=>{review=true;$('case').requestSubmit()}
   }
   if(review)$('warning').innerHTML=''
   snapshot={...input,...scanTrace(),sampleDate:$('sampleDate').value,hints:Object.fromEntries(rules.map(r=>[r.id,$('hint'+r.id).textContent])),date:new Date().toLocaleString()};result=ans
   $('analysis').innerHTML='<div class="row"><h1>分析结果</h1><button id="go">查看报告 →</button></div>'+contents()+'<button id="back">返回核对</button>'
   $('go').onclick=()=>page('report');$('back').onclick=()=>page('entry');report();page('analysis')
  }catch{$('warning').textContent='分析失败，请检查本地服务及输入。'}
  finally{if(ver===revision)$('run').disabled=false}
 }
 all('nav button').forEach(b=>b.onclick=()=>page(b.dataset.page))
 all('[data-open]').forEach(b=>b.onclick=()=>page(b.dataset.open))
 $('reset').onclick=()=>{if(confirm('清除此会话全部输入与结果？已手动加密归档不受影响。'))location.reload()}
 $('case').reset();refresh();page(new URLSearchParams(location.search).get('view')==='entry'?'entry':'home')
}
$('entry').inert=true
start().then(()=>{$('entry').inert=false}).catch(()=>{$('banner').textContent='加载检验目录或规则失败，请检查本地服务并刷新。'})
