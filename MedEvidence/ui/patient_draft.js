// Patient facts are rendered from the active evaluation, never from generated text.
function setPatientView(active){
 $('languageAudience').setAttribute('aria-pressed',String(active))
 $('languageAudience').textContent=active?'返回医生复核':'仅预览患者正文'
 $('clinicianChecklist').hidden=active
 $('languageOutput').classList.toggle('patientOnly',active)
 $('languagePanel').classList.toggle('readingDraft',active)
}
$('languageAudience').onclick=()=>setPatientView(!$('clinicianChecklist').hidden)

function scopeChanged(){
 clearLanguage()
 $('languageRun').disabled=!document.querySelector('#languageScope input:checked,#reportExtras input:checked')
}
function renderExtras(){
 const group=$('reportExtras')
 group.replaceChildren()
 if(!result)return
 function add(key,title){
  const label=node('label'),box=node('input')
  box.type='checkbox';box.checked=true;box.value=key;box.onchange=scopeChanged
  label.append(box,title)
  group.append(label)
 }
 if(fields.some(([id])=>id in snapshot.data))add('labs','常规检验与参考区间')
 if(result.combined.length)add('combined','本次全部联合分析（'+result.combined.length+' 项，包含相关检验）')
 if(result.regional?.length)add('regional','地区适用的评估结果')
 if(!group.childElementCount&&!$('languageScope').childElementCount)add('review','查看未完成原因与待核对资料')
}

function renderPatientDraft(codes,draft){
 const overview=$('patientOverview'),body=$('patientSynthesis'),review=$('clinicianChecklist')
 const extras=new Set(all('#reportExtras input:checked').map(x=>x.value))
 const modules=Object.keys(codes).map(key=>Object.keys(flags).find(k=>flags[k]===key))
 const {results:r,combined,notes,problems,blocked,pending,clips=[]}=result
 const labs=fields.filter(([id])=>id in snapshot.data)
 const labName=id=>fields.find(x=>x[0]===id)?.[1]||terms[id]||id
 const labText=id=>labName(id)+' '+snapshot.data[id]+' '+(snapshot.units[id]||'')
 const available=keys=>keys.filter(k=>labs.some(([id])=>id===k))
 const population=(el,id)=>{
  const text=result.population.items[id]?.patient
  if(text)el.append(node('p',text))
 }
 function source(el,title,detail){
  const fold=node('details')
  fold.append(node('summary','查看依据 · '+title))
  fold.className='draftSource'
  if(detail)fold.append(node('p',detail))
  el.append(fold)
  return fold
 }
 const warnings=[]
 const dual=combined.find(i=>i.id==='K02')?.gfr
 const renalConflict=dual&&r.K&&r.K[2]!==dual.code
 const glucoseConflict=combined.some(i=>i.id==='G01'&&i.discordant)
 if(extras.has('combined')){
  if(renalConflict&&modules.includes('K'))warnings.push('两种肾功能估算分级不同，请让医生结合既往结果和尿检复核。')
  if(glucoseConflict)warnings.push('空腹血糖与糖化血红蛋白的分层不同，请医生复核。')
 }
 if(problems.length)warnings.push('部分检验结果相互矛盾，请先核对原单。'+(result.review_fields.includes('tsat')?'本次暂不判断是否缺铁。':''))
 if(clips.length)warnings.push('部分指标超出模型常见范围，已隐藏 IFX 预测，请医生复核。')
 if(Object.keys(blocked).length)warnings.push(Object.keys(blocked).map(k=>patientNames[k]).join('、')+'尚无可用结论。')
 const gaps=pending.map(k=>[k,statusFor(k)])
 if(gaps.length)warnings.push('有 '+gaps.length+' 项联合分析未出具结果，不能据此排除异常。')
 overview.append(node('small',(snapshot.sampleDate?'采样 '+snapshot.sampleDate+' · ':'')+snapshot.date+' · 科研草稿，仅覆盖勾选范围'))
 if(warnings.length)overview.append(node('p',warnings.join(' ')))
 const summaries={I:()=> '第 52 周黏膜愈合的估计概率为 '+pct(r.I.prob),
  K:()=> '肾脏过滤能力估算值为 '+renalValue(r.K[0])+' mL/min/1.73 m²（'+r.K[2]+'）',
  H:()=> '血红蛋白为 '+(result.converted.HB0??snapshot.data.HB0)+' g/L',
  L:()=> '肝纤维化初筛评分为 '+r.L[0].toFixed(3)}
 if(modules.length)overview.append(node('p','本次评估中，'+modules.map(k=>summaries[k]()).join('；')+'。'))
 const repeat=new Map()
 function record(keys,title){
  for(const id of available(keys)){
   if(!repeat.has(id))repeat.set(id,new Set())
   repeat.get(id).add(title)
  }
 }
 const questions=[]
 for(const k of modules){
  const key=flags[k],item=node('li')
  item.append(node('strong',patientNames[k]),node('p',draft.notes[key]),node('p',languageInfo.branches[key][codes[key]]))
  if(k==='K'){
   const details=node('div')
   details.innerHTML=renalText(r.K,true)
   item.append(details)
  }
  if(k==='I'){
   const factors=r.I.parts.filter(([,v])=>v!==0).slice(0,3).map(([name,v])=>name.replaceAll(' × ','和')+'（使估算'+(v>0?'升高':'降低')+'）')
   if(factors.length)item.append(node('p','在这次模型计算中，影响较大的因素包括'+factors.join('、')+'。这反映研究中的关联，不能说明改变这些指标会改变疗效。'))
  }
  if(k==='L')item.append(node('p','年龄、肝酶和血小板共同参与计算，分组根据未舍入的结果确定。'))
  if(k==='H')item.append(node('p','这里采用世界卫生组织的分级标准，可能与检验单的参考范围不同。'))
  population(item,k)
  const [title,detail]=sources[k].split('｜')
  const evidence=source(item,title,detail)
  if(k==='I'){
   const links=node('p')
   links.innerHTML=ifxLinks()
   evidence.append(node('p',ifxPaper.title),links)
  }
  record(need[k],patientNames[k])
  questions.push(draft.questions[key])
  $('languageQuestions').append(item)
 }
 if(extras.has('labs')){
  const assessed=available(Object.keys(snapshot.ranges)).length
  body.append(node('h3','检验单上有哪些偏离？'),node('p','已录入 '+labs.length+' 项，其中 '+assessed+' 项可对照本次参考区间，'+notes.length+' 项超出范围。未提供区间的项目不判断高低。'))
  for(const [id,flag] of notes){
   const [lo,hi]=snapshot.ranges[id]
   const range=lo==null?'≤ '+hi:hi==null?'≥ '+lo:lo+' 至 '+hi
   body.append(node('p',labText(id)+' · '+flag+'（参考范围 '+range+' '+snapshot.units[id]+'）'))
  }
  if(notes.length)questions.push('哪些偏离需要和以前的检验单一起看？')
 }
 if(extras.has('combined')){
  body.append(node('h3','把相关检查放在一起看'))
  for(const item of combined){
   const rule=rules.find(x=>x.id===item.id)
   const title=item.plain||({L04:'未来肝癌风险分组',L05:'肝脏纤维化筛查'})[item.id]||rule.title
   const section=node('div')
   section.append(node('strong',title),node('p',item.patient))
   const inputs=available(rule.keys)
   if(inputs.length)section.append(node('small','相关检查　'+inputs.map(labText).join('、')))
   population(section,item.id)
   source(section,rule.source,[rule.gate,rule.url].filter(Boolean).join(' · '))
   record(rule.keys,title)
   body.append(section)
  }
 }
 const shared=[...repeat].filter(([,titles])=>titles.size>1)
 const linked=shared.filter(([id])=>extras.has('labs')&&notes.some(([k])=>k===id))
 if(linked.length){
  overview.append(node('p',linked.map(([id,titles])=>labName(id)+'超出本次参考范围，同时用于'+[...titles].join('、')).join('。')+'。这些计算共享输入，不能简单把提示次数相加。'))
 }
 if(shared.length){
  const fold=node('details')
  fold.append(node('summary','哪些结果用到了同一项检查？'))
  for(const [id,titles] of shared)fold.append(node('p',labName(id)+'是以下分析的相关指标之一，涉及'+[...titles].join('、')+'。'))
  fold.append(node('p','同一数值可能影响多项计算，不能把这些结果当作互相独立的证据，也不能由此推断病因。'))
  body.append(fold)
 }
 if(extras.has('regional')){
  body.append(node('h3','按适用地区评估'))
  for(const entry of result.regional){
   body.append(node('strong',entry.title),node('p',entry.summary))
   source(body,entry.source,entry.conditions)
  }
 }
 if(warnings.length)questions.push('还需要核对哪些原始结果或补充哪些资料？')
 if(questions.length){
  body.append(node('h3','和医生讨论时可以问'))
  for(const q of new Set(questions))body.append(node('p',q))
 }
 body.append(node('p','请带原始检验单与医生讨论，不要根据这份草稿自行停药或更换治疗。'))
 const checks=[...problems]
 if(renalConflict)checks.push('eGFRcr 与 eGFRcr-cys 分级不一致（'+r.K[2]+' / '+dual.code+'），结合既往结果及尿检复核，不取平均。')
 if(glucoseConflict)checks.push('GLU 与 HbA1c 分层不一致，需复核。')
 if(labs.length>available(Object.keys(snapshot.ranges)).length)checks.push('未提供参考区间　'+labs.filter(([id])=>!snapshot.ranges[id]).map(([id])=>terms[id]||id).join('、'))
 if(clips.length)checks.push('IFX · 核对原始数值及单位　'+clips.map(clinical).join('、'))
 for(const [k,reason] of Object.entries(blocked))checks.push(names[k]+' · '+reason)
 for(const [k,state] of gaps)checks.push(paperName(k)+' · '+state.name+'　'+state.why)
 if(r.K?.[1]==='review_young_adult')checks.push('eGFRcr · 复核青年公式适用性')
 for(const entry of result.regional||[])if(entry.status!=='ok')checks.push(entry.title+' · '+entry.summary)
 review.append(node('h3','医生复核 · 全次评估'))
 if(!checks.length)review.append(node('p','程序未列出待补资料。仍需对照原单、适用条件和患者表述。'))
 for(const check of new Set(checks))review.append(node('p',check))
}
