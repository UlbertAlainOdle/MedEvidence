// Outcome data stays outside the single-case and batch prediction payloads.
let cohortId='',validationRevision=0,matched=[],omissions=[],summaryData=null
function clearOutcomes(){
 validationRevision++
 matched=[];omissions=[];summaryData=null
 $('outcomeFile').value='';$('outcomeStatus').textContent=''
 $('outcomePreview').hidden=$('scoreExport').hidden=$('scoreCohort').disabled=true
 $('pairOK').checked=false;$('scoreResults').replaceChildren()
}
function resetValidation(done=false){
 clearOutcomes()
 cohortId=done&&batchOutput.some(r=>r.result?.results?.I)?crypto.randomUUID():''
 $('validation').hidden=!cohortId;$('validation').open=false
}
$('outcomeClear').onclick=clearOutcomes
$('outcomeTemplate').onclick=()=>downloadLocal('IFX-'+cohortId+'.csv','\uFEFFbatch_id,row,healed52\n'+batchOutput.map(r=>cohortId+','+r.row+',').join('\n'),'text/csv')
$('outcomePick').onclick=()=>$('outcomeFile').click()
function alignOutcomes(text){
 const lines=text.trim().split(/\r?\n/)
 if(lines.shift()!=='batch_id,row,healed52')throw Error('请使用下载的三列 CSV 模板。')
 const ids=new Set(batchOutput.map(r=>String(r.row))),values=new Map()
 for(const line of lines){
  const [batch,row,value,...rest]=line.split(',').map(s=>s.trim().replace(/^"([^"]*)"$/,'$1'))
  if(batch!==cohortId||!ids.has(row)||rest.length||value===undefined)throw Error('批次、原表行号或列数不匹配，请使用本次模板。')
  if(values.has(row))throw Error('重复行号 '+row+'，请核对。')
  if(!['','0','1'].includes(value))throw Error('原表第 '+row+' 行的结局只能为 0、1 或空白。')
  values.set(row,value)
 }
 const pairs=[],excluded=[]
 for(const r of batchOutput){
  const value=values.get(String(r.row)),prob=r.result?.results?.I?.prob
  const reason=r.skip?'跳过':r.error?'评估失败':!Number.isFinite(prob)?(r.result?.blocked?.I||'未出具 IFX 预测'):!value?'缺少结局':''
  if(reason)excluded.push({row:r.row,reason})
  else pairs.push([prob,Number(value)])
 }
 return {pairs,excluded}
}
$('outcomeFile').onchange=async()=>{
 const file=$('outcomeFile').files[0]
 clearOutcomes()
 const revision=validationRevision
 if(!file||!cohortId)return
 try{
  if(file.size>100000)throw Error('文件过大，请仅导入本批次结局模板。')
  const text=await file.text()
  if(revision!==validationRevision)return
  const {pairs,excluded}=alignOutcomes(text)
  matched=pairs;omissions=excluded
  const n=pairs.filter(p=>p[1]).length
  $('outcomeStatus').textContent='配对 '+pairs.length+' / '+batchOutput.length+' 行 · 愈合 '+n+' · 未愈合 '+(pairs.length-n)+' · 排除 '+excluded.length+' 行'
  if(!n||n===pairs.length)$('outcomeStatus').textContent+='。需同时有两类结局才能计算比较指标。'
  else $('outcomePreview').hidden=false
  if(excluded.length)tableInto($('scoreResults'),['原表行号','排除原因'],excluded.map(x=>[x.row,x.reason]))
 }catch(e){$('outcomeStatus').textContent=e.message}
}
$('pairOK').onchange=()=>$('scoreCohort').disabled=!$('pairOK').checked
$('scoreCohort').onclick=async()=>{
 if(!$('pairOK').checked||!matched.length)return
 const rev=validationRevision
 $('scoreCohort').disabled=true
 try{
  const res=await fetch('/validation',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pairs:matched})})
  const stats=await res.json()
  if(rev!==validationRevision)return
  if(!res.ok)throw Error(stats.error||'验证失败')
  summaryData={batch:cohortId,version:workspaceVersion,endpoint:'IFX 52 周黏膜愈合 · 主模型',date:new Date().toISOString(),total:batchOutput.length,excluded:omissions,...stats}
  renderValidation(stats)
  $('outcomePreview').hidden=true;$('scoreExport').hidden=false
 }catch(e){if(rev===validationRevision){$('outcomeStatus').textContent=e.message;$('scoreCohort').disabled=false}}
}
$('scoreExport').onclick=()=>{
 if(summaryData&&confirm('科研汇总包含曲线和排除行号，请仅保存至授权位置。'))downloadLocal('IFX-validation.json',JSON.stringify(summaryData,null,2))
}
function validationPlot(name,points,x,y,diagonal,step=false){
 const coords=points.map(([a,b],i)=>[42+248*a,177-160*b])
 const path=coords.map(([a,b],i)=>!i?'M'+a+' '+b:step?'V'+b+' H'+a:'L'+a+' '+b).join(' ')
 return '<div><b>'+name+'</b><svg viewBox="0 0 310 215" role="img" aria-label="'+name+'"><path d="M42 17V177H290" stroke="currentColor" fill="none"/><path d="M42 '+(diagonal?177:177-160*summaryData.positive/summaryData.n)+' L290 '+(diagonal?17:177-160*summaryData.positive/summaryData.n)+'" stroke="currentColor" stroke-dasharray="4 4" opacity=".4"/><path d="'+path+'" fill="none" stroke="var(--teal)" stroke-width="2.5"/>'+ (name==='校准图'?coords.map(([a,b])=>'<circle cx="'+a+'" cy="'+b+'" r="4" fill="var(--teal)"/>').join(''):'')+'<g fill="currentColor" font-size="11"><text x="12" y="11">'+y+'</text><text x="26" y="25">1</text><text x="28" y="186">0</text><text x="287" y="191">1</text><text x="130" y="205">'+x+'</text></g></svg></div>'
}
function renderValidation(s){
 const root=$('scoreResults'),m=s.confusion
 root.innerHTML='<h3>IFX 主模型 · 第 52 周黏膜愈合</h3><p>按 '+pct(s.threshold)+' 分类，愈合为阳性。队列独立性须由研究者核实。样本稀少或重复时区间可能退化，不代表个体预测可信度。</p>'
 const graphs=node('div');graphs.className='validationPlots'
 graphs.innerHTML=validationPlot('ROC',s.curves.roc,'假阳性率','真阳性率',true)+validationPlot('PR',s.curves.pr,'召回率','精确率',false,true)+validationPlot('校准图',s.calibration.map(v=>[v.predicted,v.observed]),'平均预测概率','实际愈合率',true)
 root.append(graphs)
 function table(title,headers,rows){
  const box=node('div');root.append(node('h3',title),box);tableInto(box,headers,rows)
 }
 const labels={auc:'ROC AUC',ap:'平均精确率 AP',brier:'Brier 分数',accuracy:'准确率',sensitivity:'敏感度',specificity:'特异度'}
 table('模型表现',['指标','估计值','95% Bootstrap 区间'],Object.entries(labels).map(([k,v])=>[v,s.metrics[k].toFixed(3),s.intervals[k].map(x=>x.toFixed(3)).join(' – ')]))
 root.append(node('p',s.method))
 table('混淆矩阵',['实际结局','预测愈合','预测未愈合'],[['愈合',m.tp,m.fn],['未愈合',m.fp,m.tn]])
 table('校准分组 · 仅显示非空组',['概率范围','例数','平均预测概率','实际愈合率'],s.calibration.map(x=>['['+x.bin*20+'%, '+(x.bin+1)*20+'%'+(x.bin===4?']':')'),x.n,pct(x.predicted),pct(x.observed)]))
 if(omissions.length)table('排除明细',['原表行号','原因'],omissions.map(x=>[x.row,x.reason]))
}
const visits=new Map()
function dropVisits(){
 visits.clear()
 $('trendPlot').replaceChildren()
 $('pinCount').textContent=''
}
$('clearVisits').onclick=()=>{dropVisits();$('visitTable').replaceChildren();$('trendStatus').textContent='已清空临时对照。'}
function drawVisits(series){
 const root=$('trendPlot')
 root.replaceChildren()
 const select=node('select'),plot=node('div')
 select.setAttribute('aria-label','随访趋势指标')
 for(const [key,,unit] of fields){
  if(series.filter(v=>Number.isFinite(v.values[key])).length>=2)select.add(new Option(terms[key]+' · '+unit,key))
 }
 if(!select.options.length)return
 const draw=()=>{
  const k=select.value,points=series.filter(v=>Number.isFinite(v.values[k]))
  const vals=points.map(v=>v.values[k]),min=Math.min(...vals),max=Math.max(...vals)
  const start=Date.parse(points[0].date),span=Date.parse(points.at(-1).date)-start
  const xy=points.map(v=>[42+470*(Date.parse(v.date)-start)/span,max===min?94:150-116*(v.values[k]-min)/(max-min)])
  plot.innerHTML='<svg viewBox="0 0 560 202" role="img" aria-label="按采样日期绘制的实测值"><path d="M42 15V165H515" fill="none" stroke="currentColor" opacity=".4"/><polyline fill="none" stroke="var(--teal)" stroke-width="2.5" points="'+xy.map(v=>v.join(',')).join(' ')+'"/>'+xy.map(([x,y],i)=>'<circle cx="'+x+'" cy="'+y+'" r="4" fill="var(--teal)"><title>'+points[i].date+' · '+vals[i]+'</title></circle>').join('')+'<g font-size="12" fill="currentColor"><text x="4" y="30">'+max+'</text><text x="4" y="155">'+min+'</text><text x="22" y="187">'+points[0].date+'</text><text x="530" y="187" text-anchor="end">'+points.at(-1).date+'</text></g></svg>'
  const table=node('div')
  tableInto(table,['采样日期',select.selectedOptions[0].text,'较上次可比值变化'],points.map((v,i)=>[v.date,vals[i],i?Number((vals[i]-vals[i-1]).toPrecision(6)):'—']))
  plot.append(table)
 }
 select.onchange=draw;root.append(select,plot);draw()
}

function clearTrend(){
 $('trendPlot').replaceChildren()
 $('trendPanel').hidden=true
 $('priorDate').value=$('currentDate').value=''
 $('samePerson').checked=false
 $('trendPlot').replaceChildren();$('visitTable').replaceChildren();$('trendStatus').textContent=''
}
function prepareTrend(){
 clearTrend()
 if(archiveOpen?.kind!=='single'||!result||!snapshot)return
 $('trendPanel').hidden=false
 $('pinCount').textContent=visits.size?'已暂存 '+visits.size+' 份历史样本，请核对后再加入同一患者的记录。':''
 $('priorDate').value=archiveOpen.snapshot.sampleDate||''
 $('currentDate').value=snapshot.sampleDate||''
 $('priorDate').disabled=!!archiveOpen.snapshot.sampleDate
 $('currentDate').disabled=!!snapshot.sampleDate
 $('trendStatus').textContent='请使用采样日期，不能以归档时间代替。'
}
for(const id of ['priorDate','currentDate','samePerson'])$(id).oninput=()=>{
 $('trendPlot').replaceChildren();$('visitTable').replaceChildren();$('trendStatus').textContent=''
 if(id!=='samePerson')$('samePerson').checked=false
}
// Older archives stored the warning without the affected fields. Work on a
// separate set so the decrypted record and its original units remain intact.
function visitReview(sample,assessment,date){
 const excluded=new Set(assessment.review_fields||[])
 const reasons=[]
 const {data,units}=sample
 const raw=k=>terms[k]+' '+data[k]+' '+(units?.[k]||'单位不明')
 for(const key of ['hdl','ldl']){
  if(!Number.isFinite(data.tc)||!Number.isFinite(data[key]))continue
  const known=units?.tc==='mmol/L'&&units?.[key]==='mmol/L'
  if(known&&data[key]<=data.tc)continue
  excluded.add('tc')
  excluded.add(key)
  reasons.push(raw(key)+(known?' 超过 ':' 与 ')+raw('tc')+(known?'':'，单位需核实'))
 }
 const reason=reasons.length?date+'　'+reasons.join('；')+'。相关值待核对，不计差值和趋势点。':''
 return {excluded,reason}
}
$('compareVisits').onclick=()=>{
 $('visitTable').replaceChildren();$('trendPlot').replaceChildren()
 if(!archiveOpen?.snapshot||!snapshot||!result)return
 const prev=archiveOpen.snapshot,now=snapshot,a=$('priorDate').value,b=$('currentDate').value
 const fail=msg=>$('trendStatus').textContent=msg
 if(!!archiveOpen.synthetic!==example)return fail('示例与非示例数据不能混合对照。')
 if(!a||!b||a>=b||new Date(b)>new Date())return fail('请核对采样日期，归档样本须早于当前样本，不能使用未来日期。')
 if(!$('samePerson').checked)return fail('请先确认同一患者及检测条件。')
 if(prev.data.sex&&now.data.sex&&prev.data.sex!==now.data.sex)return fail('两次性别字段不同，请核对记录。')
 if(prev.data.age&&now.data.age&&now.data.age<prev.data.age)return fail('当前年龄小于归档年龄，请核对记录。')
 const rows=[],oldValues={},newValues={}
 const prior=visitReview(prev,archiveOpen.result,a),current=visitReview(now,result,b)
 function value(s,r,review,k,u){
  if(review.excluded.has(k))return
  const original=s.data[k]
  if(!Number.isFinite(original))return
  if(s.units?.[k]===u)return original
  if(Number.isFinite(r.converted?.[k]))return r.converted[k]
 }
 for(const [k,,u] of fields){
  const x=value(prev,archiveOpen.result,prior,k,u),y=value(now,result,current,k,u)
  if(Number.isFinite(x))oldValues[k]=x
  if(Number.isFinite(y))newValues[k]=y
  if(!Number.isFinite(x)||!Number.isFinite(y))continue
  const delta=Number((y-x).toPrecision(6))
  rows.push([terms[k],u,x,y,(delta>0?'+':'')+delta])
 }
 function showExclusions(items){
  for(const entry of items)if(entry.reason)$('trendStatus').append(node('br'),node('span',entry.reason))
 }
 if(!rows.length){
  fail('没有可比的同项结果。')
  showExclusions([prior,current])
  return
 }
 const id=archiveOpen.date
 const next=new Map(visits)
 next.set(id,{date:a,values:oldValues,reason:prior.reason,sex:prev.data.sex,age:prev.data.age})
 const timeline=[...next.values(),{date:b,values:newValues,reason:current.reason,age:now.data.age,sex:now.data.sex}].sort((x,y)=>x.date.localeCompare(y.date))
 if(new Set(timeline.map(v=>v.date)).size!==timeline.length||timeline.at(-1).date!==b)return fail('采样日期重复或顺序冲突，请核对日期。')
 const ages=timeline.map(v=>v.age).filter(Number.isFinite)
 if(new Set(timeline.map(v=>v.sex).filter(Boolean)).size>1||ages.some((v,i)=>i&&v<ages[i-1]))return fail('已选历史样本的年龄顺序或性别不一致，请先核对。')
 visits.set(id,next.get(id))
 $('pinCount').textContent='已加入 '+timeline.length+' 个采样时间点 · 按实际时间间隔绘图，只显示有值的时间点。'
 drawVisits(timeline)
 $('trendStatus').textContent='下表对照本次打开的历史样本和当前样本，共 '+rows.length+' 项可比 · 仅显示实测差值，未推断疗效或病情。缺失、待核对或单位不明的项目不作比较。'
 showExclusions(timeline)
 tableInto($('visitTable'),['指标','标准单位',a,b,'变化量'],rows)
}
function updateReview(){
 const meta=$('analysis').querySelector('.reportMeta')
 if(meta)meta.innerHTML=reportMeta()
 report(false)
}
function reviewTools(){
 const panel=node('details')
 panel.className='reviewTools'
 panel.append(node('summary',snapshot.signoff?'复核记录':'复核本次报告'))
 if(snapshot.signoff){
  panel.append(node('p','复核人代号 '+snapshot.signoff.by+' · '+snapshot.signoff.at))
  const undo=node('button','撤销本次复核')
  undo.onclick=()=>{delete snapshot.signoff;updateReview()}
  panel.append(undo)
 }else{
  const code=node('input'),check=node('input'),label=node('label'),save=node('button','记录复核')
  code.id='reviewCode';code.placeholder='复核人代号（不填写患者信息）';code.maxLength=32
  code.setAttribute('aria-label','复核人代号')
  check.type='checkbox';check.id='reviewOK';save.id='reviewSave';save.disabled=true
  label.append(check,node('span','已核对检验来源、适用条件、异常提示和两版报告内容'))
  code.oninput=check.oninput=()=>save.disabled=!code.value.trim()||!check.checked
  save.onclick=()=>{
   if(!result||!check.checked||!code.value.trim())return
   snapshot.signoff={by:code.value.trim(),at:new Date().toLocaleString(),version:workspaceVersion}
   updateReview()
  }
  panel.append(code,label,save)
 }
 panel.append(node('p','仅在当前评估记录人工复核，未经身份认证。重新计算后需再复核。'))
 $('report').querySelector('h1').before(panel)
}
$('restorePick').onclick=()=>$('restoreFile').click()
$('restoreFile').onchange=async()=>{
 const file=$('restoreFile').files[0]
 $('restoreFile').value=''
 if(!file)return
 const pass=$('restorePassword').value
 lockHistory()
 const epoch=historyEpoch
 if(!pass){$('restoreStatus').textContent='请先输入原归档口令，再选择备份。';return}
 try{
  if(file.size>10000000)throw Error()
  const v=JSON.parse(await file.text())
  if(v.version!==1||!['single','batch'].includes(v.kind)||typeof v.cipher!=='string'||unb64(v.iv).length!==12||unb64(v.salt).length!==16)throw Error()
  const key=await archiveKey(pass,unb64(v.salt))
  const raw=await crypto.subtle.decrypt({name:'AES-GCM',iv:unb64(v.iv)},key,unb64(v.cipher))
  const obj=JSON.parse(dec.decode(raw))
  if(epoch!==historyEpoch)return
  if(obj.date!==v.date||obj.kind!==v.kind||!Number.isFinite(Date.parse(obj.date))||
    (obj.kind==='single'?(!obj.result||!obj.snapshot):!Array.isArray(obj.records)))throw Error()
  for(let i=0;i<localStorage.length;i++){
   const id=localStorage.key(i)
   if(id?.startsWith(archivePrefix)&&localStorage.getItem(id)?.includes(v.cipher)){
    $('restoreStatus').textContent='该备份已存在，未重复写入。';return
   }
  }
  if(!confirm('已验证原口令。将恢复一份'+(v.kind==='single'?'单例':'批量')+'加密归档，不覆盖已有记录。确认在此浏览器保存？'))return
  const {version,date,kind,salt,iv,cipher}=v
  localStorage.setItem(archivePrefix+crypto.randomUUID(),JSON.stringify({version,date,kind,salt,iv,cipher}))
  renderHistory();$('restoreStatus').textContent='已恢复加密归档，请按原口令打开。'
 }catch{if(epoch===historyEpoch)$('restoreStatus').textContent='未恢复。请核对口令、备份格式和本地剩余空间。'}
}
