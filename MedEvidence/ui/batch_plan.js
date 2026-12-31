/* Shared single-case catalog, per-row batch configuration. No inferred history. */
let batchRegionDirectory=[],batchPlanReady=false,batchRangeTemplate={}
function setBatchRegionDirectory(groups){batchRegionDirectory=groups||[]}
const batchRegionTitles={regionalCvd:'地区 CVD 风险',regionalHisayama:'日本久山町评分',regionalMets:'地区代谢综合征',regionalLipids:'地区血脂参考分层'}
const batchYN={yes:'是 / 已确认',no:'否 / 不符合'}
const batchContextSpec=()=>({
 age:['采样年龄（周岁）',1,120,1],sex:['公式性别',{F:'女',M:'男'}],Perianal:['肛周皮赘',{'0':'无','1':'有'}],altitude:['居住海拔（m）',0,10000,0.1],
 homeRegion:['长期生活地区',batchRegionOptions()],careRegion:['长期肾病管理地区（KFRE）',batchRegionOptions()],
 sbp:['SBP（mmHg）',50,280,0.1],dbp:['DBP（mmHg）',25,180,0.1],waist:['腰围（cm）',35,250,0.1],uacr:['UACR（mg/g）',0.001,30000,0.001],ogtt:['OGTT 2h（mmol/L）',0.1,70,0.1],
 bpRx:['降压治疗',batchYN],smoke:['当前吸烟',batchYN],dm:['糖尿病史',{no:'无',treated:'已确诊并治疗',untreated:'已确诊未治疗'}],tgRx:['高 TG 药物治疗',batchYN],hdlRx:['低 HDL-C 药物治疗',batchYN],proteinuria:['尿蛋白试纸 ≥1+',batchYN],exercise:['规律运动',batchYN],lipidFasting:['空腹采血（日本版 >10h）',batchYN],ldlMethod:['LDL-C 测定方法',{direct:'直接测定',calculated:'计算值'}],waistStandard:['适用的腰围人群标准',{us:'美国',europid:'欧洲',asian:'亚洲'}]
})
function batchRegionOptions(){
 const options={}
 for(const [group,entries] of batchRegionDirectory)for(const [k,v] of entries)options[k]=group+' / '+v
 return options
}
function batchGateSpec(){
 return Object.fromEntries([...Object.entries(flags).map(([m,k])=>[k,[names[m]+'：'+labels[m],batchYN]]),...Object.entries(batchRegionTitles).map(([k,t])=>[k,[t+'：'+regionalSpec.gates[k],batchYN]])])
}
function makeBatchControl(key,spec,source={},saved={},common={}){
 const [title,kind,max,step]=spec,label=node('label',title)
 let control
 if(typeof kind==='object'){
  control=node('select');control.add(new Option('未知 / 不补充',''))
  for(const [value,text] of Object.entries(kind))control.add(new Option(text,value))
 }else{
  control=node('input');control.type='number';control.min=kind;control.max=max;control.step=step
  if(key==='age')control.step='1'
  else control.step='any'
  if(common[key]!==undefined)control.placeholder='统一值 '+common[key]
 }
 control.dataset.contextKey=key
 if(key in source){control.value=String(source[key]);control.disabled=true;control.dataset.locked='1';label.append(node('small','源表已有，保持不变'))}
 else if(key in saved)control.value=String(saved[key])
 else if(common[key]!==undefined&&control.tagName==='SELECT')control.options[0].text='继承统一值：'+common[key]
 label.append(control);return label
}
function makeBatchContext(id,spec,source={},saved={},common={}){
 $(id).replaceChildren(...Object.entries(spec).map(([k,v])=>makeBatchControl(k,v,source,saved,common)))
}
function readBatchContext(...ids){
 const data={},invalid=[]
 for(const id of ids)for(const el of $(id).querySelectorAll('[data-context-key]')){
  if(el.dataset.locked||el.value==='')continue
  if(!el.checkValidity()){invalid.push(el.dataset.contextKey);continue}
  data[el.dataset.contextKey]=el.type==='number'?Number(el.value):el.value
 }
 return {data,invalid}
}
function batchModules(id,checked,scope){
 $(id).replaceChildren(...Object.entries(names).filter(([k])=>scope.ids.has(k)).map(([k,v])=>{
  const label=node('label'),box=node('input');box.type='checkbox';box.value=k;box.checked=checked.includes(k);label.append(box,node('span',v));return label
 }))
}
function batchChecked(id){return Array.from($(id).querySelectorAll('input:checked'),x=>x.value)}
function chosenBatchModules(id){const m=batchChecked(id);return m.length?m:['R']}
function batchRulesControl(id,records,checked,withCount=false){
 $(id).replaceChildren(...records.map(r=>{
  const item=node('div');item.className='batchPlanRule'
  const label=node('label'),box=node('input');box.type='checkbox';box.value=r.id;box.checked=checked.includes(r.id)
  label.append(box,node('span',r.title));item.append(label)
  const info=node('details');info.append(node('summary',r.gate?'适用条件与资料':'所需资料'));item.append(info)
  if(r.gate){
   info.append(node('small',r.gate))
   info.open=box.checked
   box.onchange=()=>{info.open=box.checked}
  }
  if(planModule(r))info.append(node('small','需同时选择专项：'+names[planModule(r)]))
  info.append(node('small','输入：'+[...r.keys,...r.extra].map(k=>terms[k]||riskLabels[k]||k).join(r.any_input?' / ':' + ')))
  if(withCount){const count=node('small');count.dataset.ruleCount=r.id;info.append(count)}
  return item
 }))
}
function resetBatchPlan(){
 batchPlanReady=false;batchRangeTemplate={};$('batchRangeFile').value='';$('batchRangeStatus').textContent='可使用单例导出的同一格式；只补没有区间、原单位完全相同的结果。'
 for(const id of ['batchCommonGates','batchDefaultModules','batchJointPlan','batchRegionalPlan','batchExcludePlan','batchCoverage','batchRowContext','batchRowGates','batchRowModules','batchRowRules','batchEditRow'])$(id).replaceChildren()
 $('batchMissing').replaceChildren();$('batchLines').open=false;$('batchPlanStatus').textContent='';$('batchRowStatus').textContent='';$('batchRowEditor').open=false
}
function readBatchPlan(){
 if(!batchPlanReady)return {context:{},invalid:[],modules:['R'],checked:[],excluded:[]}
 const c=readBatchContext('batchCommonGates','batchRegionalPlan')
 return {context:c.data,invalid:c.invalid,modules:chosenBatchModules('batchDefaultModules'),checked:batchChecked('batchJointPlan'),excluded:batchChecked('batchExcludePlan')}
}
function initializeBatchPlan(){
 if(batchPlanReady)return
 const scope=scopeFor(batchRows)
 batchModules('batchDefaultModules',[],scope)
 $('batchDefaultModules').previousElementSibling.hidden=!$('batchDefaultModules').childElementCount
 const gateSpec=scope.filter(batchGateSpec())

 makeBatchContext('batchRegionalPlan',Object.fromEntries(Object.entries(gateSpec).filter(([k])=>k.startsWith('regional'))))
 batchRulesControl('batchJointPlan',rules.filter(r=>r.gate&&scope.ids.has(r.id)),[],true)
 batchRulesControl('batchExcludePlan',rules.filter(r=>!r.gate&&scope.ids.has(r.id)),[])
 $('batchRegionalPlan').closest('details').hidden=!$('batchRegionalPlan').childElementCount
 $('batchExcludePlan').closest('details').hidden=!$('batchExcludePlan').childElementCount
 $('batchJointPlan').closest('details').hidden=!['batchJointPlan','batchExcludePlan'].some(id=>$(id).childElementCount)
 for(const id of ['batchDefaultModules','batchCommonGates','batchJointPlan','batchRegionalPlan','batchExcludePlan'])$(id).onchange=batchPlanChanged
 $('batchRoutine').onclick=()=>{all('#batchDefaultModules input').forEach(x=>x.checked=false);batchPlanChanged()}
 $('batchAll').onclick=()=>{all('#batchDefaultModules input').forEach(x=>x.checked=true);batchPlanChanged()}
 $('batchImportRanges').onclick=()=>$('batchRangeFile').click()
 $('batchClearRanges').onclick=()=>{batchRangeTemplate={};batchPlanChanged();$('batchRangeStatus').textContent='已移除统一参考区间，原表区间保持。'}
 $('batchRangeFile').onchange=async()=>{
  const file=$('batchRangeFile').files[0],spec=batchSpec
  $('batchRangeFile').value=''
  if(!file)return
  try{
   if(file.size>100000)throw Error('文件过大')
   const doc=JSON.parse(await file.text())
   if(spec!==batchSpec||batchBusy)throw Error('表格已改变，请重新导入')
   if(doc.format!=='MedEvidence-ranges-1'||!Array.isArray(doc.rows)||!doc.rows.length||doc.rows.length>fields.length)throw Error('模板格式无效')
   const next={}
   for(const item of doc.rows){
    if(!Array.isArray(item)||item.length!==3)throw Error('模板格式无效')
    const [k,u,pair]=item
    if(k in next||!batchSpec.targets[k]?.units.includes(u)||!Array.isArray(pair)||pair.length!==2||pair.every(x=>x===null)||!pair.every(x=>x===null||Number.isFinite(x)&&x>=0&&x<=1e7)||!pair.includes(null)&&pair[0]>=pair[1])throw Error('区间、单位或字段无效')
    next[k]={unit:u,pair}
   }
   if(!confirm('已核实此本院模板适用于对应选中行相同实验室、方法、单位及适用人群？只补缺少区间的结果，不覆盖表内区间。'))return
   batchRangeTemplate=next;batchPlanChanged();$('batchRangeStatus').textContent='已采用 '+Object.keys(next).length+' 项经确认区间（仅匹配原单位且缺区间的行）'
  }catch(e){$('batchRangeStatus').textContent='导入失败：'+e.message}
 }
 $('batchEditRow').onchange=renderBatchRowEditor
 $('batchRowSave').onclick=saveBatchRowEditor
 $('batchRowReset').onclick=()=>{const r=batchRows.find(x=>String(x.row)===$('batchEditRow').value);if(r){delete r.override;batchPlanChanged();$('batchRowStatus').textContent='已重置此行补充。'}}
 batchPlanReady=true
}
function batchPlanChanged(){
 $('batchConfirmed').checked=false
 resetValidation();batchOutput=[];$('batchResultsCard').hidden=true;$('batchResults').replaceChildren();$('batchDetail').replaceChildren()

 if(batchRows.length)renderReview()
 updateBatchButtons()
}
function effectiveBatchPayload(row,plan=readBatchPlan()){
 if(!row.payload)return null
 const base=row.payload,over=row.override||{},d={...base.data}
 for(const [k,v] of Object.entries(over.noCommon?{}:plan.context))if(!(k in d))d[k]=v
 for(const [k,v] of Object.entries(over.context||{}))if(!(k in base.data))d[k]=v
 const ranges={...base.ranges}
 if(!over.noCommon)for(const [k,v] of Object.entries(batchRangeTemplate))if(k in base.data&&!(k in ranges)&&base.units[k]===v.unit)ranges[k]=[...v.pair]
 const supportedIds=new Set(tests.filter(t=>supported(t,base.data)).map(t=>t.id))
 for(const gate of Object.keys(batchRegionTitles)){
  if(!(gate in base.data)&&!tests.some(t=>t.gate===gate&&supported(t,d)))delete d[gate]
 }
 const defaults=plan.modules.filter(k=>supportedIds.has(k))
 const modules=over.modules||(row.declared?.modules?base.modules:defaults.length?defaults:['R'])
 const excluded=[...new Set([...(row.declared?.excluded?base.excluded:plan.excluded)])]
 const rawChecked=over.checked||(row.declared?.checked?base.checked:plan.checked.filter(k=>supportedIds.has(k)))
 let checked=rawChecked.filter(k=>!excluded.includes(k))
 const skip=[],issues=[]
 // The ordinary evaluator already replaces selected legacy counterparts.
 const replaced=new Set([...(d.regionalCvd==='yes'?['V01']:[]),...(d.regionalMets==='yes'?['G02']:[]),...(d.regionalLipids==='yes'?['D02']:[])])
 const active=new Set(checked.filter(k=>!replaced.has(k)))
 function conflict(keys,message){
  const found=keys.filter(k=>active.has(k))
  if(found.length>1){skip.push(...found);issues.push('研究场景冲突，暂停 '+found.join('、')+'：'+message)}
 }
 conflict(['L03','L04'],'不能同时采用不同肝病情境')
 conflict(['D02','D03'],'血脂风险场景互斥')
 conflict(['G01','E02'],'稳定期与急性期互斥')
 conflict(['K04','D02','D03'],'肾病和血脂风险场景需核对')
 if(active.has('E02'))conflict(['E02','V01','K03','K04','G02'],'急性期不能同时采用稳定期研究')
 if(active.has('G01')&&d.dm&&d.dm!=='no'){skip.push('G01');issues.push('G01：已确诊糖尿病，暂停筛查路径')}
 checked=checked.filter(k=>!skip.includes(k))
 return {payload:{...base,data:d,ranges,modules:[...modules],checked,excluded,confirmed:false,reviewed:base.reviewed===true},issues}
}
// Only missing eligibility flags can be shared. Personal values stay on their row.
function syncBatchConditions(){
 const plan=readBatchPlan(),spec=batchGateSpec(),needed={}
 for(const r of batchRows){
  if(!r.payload||r.skip||r.override?.noCommon)continue
  const p=effectiveBatchPayload(r,plan).payload
  for(const m of p.modules){
   const k=flags[m]
   if(k&&!(k in r.payload.data)&&!(k in (r.override?.context||{})))needed[k]=spec[k]
  }
 }
 makeBatchContext('batchCommonGates',needed,{},plan.context)
 $('batchConditions').hidden=!Object.keys(needed).length
}
function batchPersonalKeys(p){
 const keys=new Set()
 for(const t of tests){
  if(!supported(t,p.data))continue
  const selected=t.variant?p.data[t.gate]==='yes':t.id in names?p.modules.includes(t.id):
   !p.excluded.includes(t.id)&&(t.condition?p.checked.includes(t.id):!t.parent||p.modules.includes(t.parent))
  if(!selected)continue
  for(const k of t.context)keys.add(k)
  if(['I','V01','G02','D02','D03'].includes(t.id))keys.add('homeRegion')
  if(t.id==='H')keys.add('smoke')
  if(t.id==='G01')keys.add('dm')
  if(t.id==='G02'||t.gate==='regionalMets')keys.add('ogtt')
 }
 return keys
}
function showBatchMissing(rows,effective){
 const counts=new Map(),spec=batchContextSpec()
 effective.forEach(({payload:p},i)=>{
  for(const k of batchPersonalKeys(p)){
   if(!(k in spec)||k in p.data)continue
   if(!counts.has(k))counts.set(k,[])
   counts.get(k).push(rows[i].row)
  }
 })
 const el=$('batchMissing');el.replaceChildren()
 if(!counts.size)return
 el.append(node('h3','个人资料缺项'),node('small','请在原表或单行补充中填写。可选资料可以留空。'))
 for(const [k,ids] of counts){
  const optional=['smoke','ogtt'].includes(k)||k==='homeRegion'&&!effective.some(({payload:p})=>Object.keys(batchRegionTitles).some(g=>p.data[g]==='yes'))
  el.append(node('div',spec[k][0]+(optional?'（可选）':'')+' · '+ids.length+' 行缺失 · 原表第 '+ids.slice(0,8).join('、')+(ids.length>8?' 等':'')+' 行'))
 }
}
function updateBatchPlanSummary(){
 const plan=readBatchPlan(),valid=batchRows.filter(r=>r.payload&&!r.skip),effective=valid.map(r=>effectiveBatchPayload(r,plan))
 showBatchMissing(valid,effective)
 const counts=node('div');counts.className='batchReadiness'
 const joint=plan.checked.length,regions=Object.keys(batchRegionTitles).filter(k=>plan.context[k]==='yes').length
 $('batchRegionCount').textContent=regions?'已勾选 '+regions+' 项':''
 $('batchJointCount').textContent=joint?'已勾选 '+joint+' 项':''
 for(const [k,title] of Object.entries(names)){
  const selected=effective.filter(x=>x.payload.modules.includes(k)),ready=selected.filter(x=>need[k].every(key=>key===flags[k]?x.payload.data[key]==='yes':key in x.payload.data))
  if(!selected.length)continue
  counts.append(node('span',title+'　'+ready.length+' / '+selected.length))
 }
 if(counts.childElementCount)counts.prepend(node('small','基本资料齐备 / 已选行'))
 $('batchCoverage').replaceChildren(counts)
 for(const label of $('batchJointPlan').querySelectorAll('[data-rule-count]')){
  const rule=rules.find(r=>r.id===label.dataset.ruleCount)
  const ready=effective.filter(x=>(rule.any_input?rule.keys.some(k=>k in x.payload.data):rule.keys.every(k=>k in x.payload.data))&&rule.extra.every(k=>k in x.payload.data)).length
  label.textContent='所需检验及补充输入 '+ready+' / '+valid.length+' 行已具备（仍须核实适用条件）'
 }
 $('batchPlanStatus').textContent=plan.invalid.length?'统一资料存在无效值：'+plan.invalid.join('、'):''
}
function renderBatchRowEditor(){
 const id=$('batchEditRow'),previous=id.value,valid=batchRows.filter(r=>r.payload)
 id.replaceChildren(...valid.map(r=>new Option('原表第 '+r.row+' 行',String(r.row))))
 if(valid.some(r=>String(r.row)===previous))id.value=previous
 const r=valid.find(r=>String(r.row)===id.value)
 if(!r){for(const k of ['batchRowContext','batchRowGates','batchRowModules','batchRowRules'])$(k).replaceChildren();return}
 const plan=readBatchPlan(),over=r.override||{},source=r.payload.data,common=over.noCommon?{}:plan.context
 const scope=scopeFor([r])
 const eff=effectiveBatchPayload(r,plan).payload
 makeBatchContext('batchRowContext',scope.filter(batchContextSpec()),source,over.context||{},common)
 makeBatchContext('batchRowGates',scope.filter(batchGateSpec()),source,over.context||{},common)
 $('batchRowOwnPlan').checked=!!over.modules
 $('batchRowNoCommon').checked=!!over.noCommon
 batchModules('batchRowModules',over.modules||eff.modules,scope);batchRulesControl('batchRowRules',rules.filter(x=>x.gate&&scope.ids.has(x.id)),over.checked||eff.checked)
 function filterRowInputs(){
  const own=$('batchRowOwnPlan').checked
  const inherited=effectiveBatchPayload({...r,override:{noCommon:$('batchRowNoCommon').checked}},plan).payload
  const modules=own?chosenBatchModules('batchRowModules'):inherited.modules
  const checked=own?batchChecked('batchRowRules'):inherited.checked
  const data={...inherited.data,...readBatchContext('batchRowGates','batchRowContext').data}
  const keys=batchPersonalKeys({...inherited,modules,checked,data})
  for(const m of modules)keys.add(flags[m])
  for(const el of all('#batchRowContext [data-context-key],#batchRowGates [data-context-key]')){
   const k=el.dataset.contextKey
   el.parentElement.hidden=!(keys.has(k)||k in batchRegionTitles||k in (over.context||{}))||
    (el.dataset.locked&&el.closest('#batchRowContext')!==null)
  }
 }
 for(const id of ['batchRowOwnPlan','batchRowModules','batchRowRules','batchRowGates','batchRowNoCommon','batchRowContext'])$(id).onchange=filterRowInputs
 filterRowInputs()
 $('batchRowStatus').textContent=Object.keys(over.context||{}).length||over.modules||over.noCommon?'此行已有独立设置。':'此行继承统一设置（表内值优先）。'
}
function saveBatchRowEditor(){
 const r=batchRows.find(x=>String(x.row)===$('batchEditRow').value)
 if(!r?.payload)return
 const {data,invalid}=readBatchContext('batchRowContext','batchRowGates')
 if(invalid.length){$('batchRowStatus').textContent='请核对无效值：'+invalid.join('、');return}
 const own=$('batchRowOwnPlan').checked
 r.override={context:data,noCommon:$('batchRowNoCommon').checked,...(own?{modules:chosenBatchModules('batchRowModules'),checked:batchChecked('batchRowRules')}:{} )}
 batchPlanChanged();$('batchRowStatus').textContent='已保存此行设置，请重新确认。'
}
function updateBatchPlanBusy(){
 if(!batchPlanReady)return
 for(const x of $('batchReviewCard').querySelectorAll('#batchPlan input,#batchPlan select,#batchPlan button,#batchRowEditor input,#batchRowEditor select,#batchRowEditor button'))x.disabled=batchBusy||!!x.dataset.locked
}
function batchResultCoverage(){
 const root=$('batchResultCoverage'),rows=batchOutput,done=rows.filter(r=>r.result)
 const skipped=rows.filter(r=>r.skip).length,failed=rows.length-done.length-skipped
 const deviants=done.filter(r=>batchDeviations(r.result).length)
 const trusted=deviants.filter(r=>r.deviationTrusted).length
 const pending=done.filter(r=>batchBaseStatus(r)!=='完成'||(!r.deviationTrusted&&batchDeviations(r.result).length)).length
 const metrics=[['原表行数',rows.length],['已评估',done.length],['待核对或部分未出结果',pending],['未评估',failed],['跳过',skipped]]
 const lines=[]
 for(const [k,title] of Object.entries(names)){
  const selected=done.filter(r=>r.payload.modules.includes(k))
  if(!selected.length)continue
  const values=selected.map(r=>r.result.results[k]).filter(x=>x!=null)
  lines.push(title+'　'+values.length+' / '+selected.length+' 行出结果')
  if(k==='I'&&values.length){
   const pos=values.filter(x=>x.positive).length
   lines.push('IFX 第 52 周黏膜愈合预测　预测愈合 '+pos+' 行，预测未愈合 '+(values.length-pos)+' 行。仅为模型分类，未统计实际结局。')
   lines.push('IFX 输入偏离 '+deviants.length+' 行，其中已信任 '+trusted+' 行，待核对 '+(deviants.length-trusted)+' 行。')
  }
 }
 const withRanges=done.filter(r=>Object.keys(r.payload.ranges||{}).length)
 if(withRanges.length)lines.push('提供参考区间的 '+withRanges.length+' 行中，'+withRanges.filter(r=>r.result.notes.length).length+' 行至少有一项超出所填区间。')
 const joint=done.filter(r=>r.result.combined?.length).length,regional=done.filter(r=>r.result.regional?.some(x=>['ok','partial'].includes(x.status))).length
 if(joint)lines.push('有联合分析结果 '+joint+' 行。')
 if(regional)lines.push('有地区研究结果 '+regional+' 行。')
 const title=node('div'),save=node('button','下载汇报 TXT')
 title.className='row';title.append(node('h3','本批次汇报'),save)
 const stats=node('div');stats.className='batchTotals'
 for(const [name,value] of metrics){
  const group=node('div');group.append(node('small',name),node('b',value));stats.append(group)
 }
 const note='按原表行统计。待核对行计入已评估，专项分母为已评估且选择该项的行。'
 root.replaceChildren(title,stats,...lines.map(x=>node('div',x)),node('p',note))
 save.onclick=()=>{
  if(!confirm('下载本批次明文汇总？请保存至授权位置。'))return
  const text=['MedEvidence　批量检测汇报 · 仅供科研',new Date().toLocaleString(),...metrics.map(([k,v])=>k+'　'+v),...lines,note]
  downloadLocal('MedEvidence-batch-report.txt','\uFEFF'+text.join('\r\n'),'text/plain;charset=utf-8')
 }
}
