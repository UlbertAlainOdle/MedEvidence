/* Browser-held workspace state. Patient inputs are never persisted automatically. */
const workspaceVersion='1.0.0'
let batchRows=[],batchOutput=[],batchBusy=false,archivePending=null,archiveOpen=null,historyEpoch=0
let batchSpec=null,mapControls=[],batchStage=1
const enc=new TextEncoder(),dec=new TextDecoder()
const archivePrefix='MedEvidence.archive.v1.'
function node(tag,text){const e=document.createElement(tag);if(text!==undefined)e.textContent=String(text);return e}
function downloadLocal(name,data,type='application/json'){
 const a=node('a');a.download=name;a.href=URL.createObjectURL(new Blob([data],{type}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
function csvCell(value){return '"'+String(value).replaceAll('"','""')+'"'}
function tableInto(target,heads,rows){
 const sc=node('div');sc.className='tableScroll'
 const tab=node('table'),thead=node('thead'),tr=node('tr')
 heads.forEach(h=>tr.append(node('th',h)));thead.append(tr);tab.append(thead)
 const body=node('tbody')
 for(const row of rows){const r=node('tr');row.forEach(v=>r.append(node('td',v)));body.append(r)}
 tab.append(body);sc.append(tab);target.replaceChildren(sc)
}
function rowDetails(target,rows){
 if(!rows.length)return
 const label=node('label','查看完整行数据 / 结果'),select=node('select'),pre=node('pre')
 rows.forEach(row=>select.append(new Option('表格第 '+row.row+' 行',String(row.row))))
 const show=()=>{pre.textContent=JSON.stringify(rows.find(r=>String(r.row)===select.value),null,2)}
 select.onchange=show;label.append(select);target.append(label,pre);show()
}
const batchSteps=all('.batchSteps button')
function syncBatchSteps(){
 const ready=[true,!!batchSpec,!!batchRows.length,!!batchOutput.length]
 batchSteps.forEach((button,i)=>{
  const current=i+1===batchStage
  button.classList.toggle('current',current)
  button.disabled=batchBusy||!ready[i]
  if(current)button.setAttribute('aria-current','step')
  else button.removeAttribute('aria-current')
  $(button.getAttribute('aria-controls')).hidden=!current
 })
}
function setBatchStage(stage){
 const changed=stage!==batchStage
 batchStage=stage
 syncBatchSteps()
 if(changed&&!$('batch').hidden)window.scrollTo(0,0)
}
batchSteps.forEach((button,i)=>button.onclick=()=>setBatchStage(i+1))
function currentMap(){
 if(!batchSpec)return {mapping:[],errors:['请先读取表格'],mapped:0,skipped:0}
 const mapping=[],errors=[],used=new Set();let mapped=0,skipped=0,labs=0
 for(const c of mapControls){
  const key=c.select.value,choice=batchSpec.targets[key]
  c.status.className=''
  if(key==='__skip__'){mapping.push(null);skipped++;c.status.textContent='已跳过';c.status.className='mappingSkipped';continue}
  if(!choice){mapping.push(null);errors.push('第 '+(c.column.index+1)+' 列待选择');c.status.textContent='待映射 / 跳过';c.status.className='mappingPending';continue}
  mapped++
  if(used.has(key)){errors.push('字段 '+key+' 重复');c.status.textContent='重复字段';c.status.className='mappingPending'}
  else{c.status.textContent='已关联';c.status.className='mappingResolved'}
  used.add(key)
  const unit=choice.units.length?c.unit.value:null
  if(choice.units.length){labs++;if(!choice.units.includes(unit)){errors.push('第 '+(c.column.index+1)+' 列需确认单位');c.status.textContent='待确认单位';c.status.className='mappingPending'}}
  if(key==='sex'&&c.column.samples.some(v=>/^[012](?:\.0)?$/.test(v.trim()))&&!c.encoding.value){errors.push('第 '+(c.column.index+1)+' 列须确认历史性别编码或跳过');c.status.textContent='待确认性别编码';c.status.className='mappingPending'}
  mapping.push(key==='sex'&&c.encoding.value?[key,unit,c.encoding.value]:[key,unit])
 }
 for(const key of used)if((key.startsWith('lo:')||key.startsWith('hi:'))&&!used.has(key.slice(3)))errors.push(key+' 缺少对应结果列')
 if(!labs)errors.push('至少映射一项检验结果')
 return {mapping,errors:[...new Set(errors)],mapped,skipped}
}
function updateBatchButtons(){
 syncBatchSteps()
 const state=currentMap()
 $('batchFile').disabled=$('batchParse').disabled=$('batchClear').disabled=$('batchHeader').disabled=batchBusy
 $('batchSheet').disabled=batchBusy||$('batchSheet').options.length<=1
 for(const c of mapControls){c.select.disabled=batchBusy||c.column.protected;c.unit.disabled=batchBusy||!batchSpec.targets[c.select.value]?.units.length;c.encoding.disabled=batchBusy||c.select.value!=='sex'}
 $('batchDropInvalid').disabled=$('batchSkipUnknown').disabled=$('batchRestoreMap').disabled=$('batchFillNative').disabled=$('batchDictionaryUnits').disabled=batchBusy||!batchSpec
 updateBatchPlanBusy()
 for(const c of $('batchPreview').querySelectorAll('input[data-batch-control]'))c.disabled=batchBusy||c.dataset.batchControl==='invalid'
 $('batchApply').disabled=batchBusy||!batchSpec||!!state.errors.length
 $('batchConfirmed').disabled=batchBusy||readBatchPlan().invalid.length>0||!batchRows.some(r=>r.payload&&!r.skip)
 $('batchRun').disabled=batchBusy||readBatchPlan().invalid.length>0||!$('batchConfirmed').checked||!batchRows.some(r=>r.payload&&!r.skip)
 $('batchExportCsv').disabled=$('batchExport').disabled=$('batchSave').disabled=batchBusy||!batchOutput.length
 if(batchSpec){
  $('batchMapCount').textContent=state.mapped+' 已关联 · '+state.skipped+' 跳过 · '+(batchSpec.columns.length-state.mapped-state.skipped)+' 待选择'
  $('batchMapStatus').textContent=state.errors.length?state.errors.join('；'):'映射完整，仍须核对预览中的值与单位。'
 }
}
function clearPreview(){
 resetValidation();batchRows=[];batchOutput=[];$('batchConfirmed').checked=false;resetBatchPlan()
 $('batchPreview').replaceChildren();$('batchResults').replaceChildren();$('batchResultCoverage').replaceChildren();$('batchDetail').replaceChildren()
 $('batchResultsCard').hidden=true;$('batchReviewCard').hidden=true;$('batchReviewStatus').textContent=''
}
function invalidateMapping(){
 clearPreview();setBatchStage(2);updateBatchButtons()
}
function clearBatch(clearFile=true,resetInput=true){
 clearPreview();batchSpec=null;mapControls=[];$('batchMapping').replaceChildren();$('batchMappingCard').hidden=true
 if(clearFile)$('batchFile').value=''
 if(resetInput){$('batchSheet').replaceChildren(new Option('第一个工作表','0'));$('batchHeader').value='1'}
 $('batchDropInvalid').checked=false;$('batchStatus').textContent='';setBatchStage(1);updateBatchButtons()
}
$('batchFile').onchange=()=>clearBatch(false)
$('batchConfirmed').onchange=updateBatchButtons
$('batchClear').onclick=()=>{if(confirm('清空本次批量数据和结果？'))clearBatch()}
$('batchHeader').onchange=()=>{clearBatch(false,false);$('batchStatus').textContent='表头行已更改，请重新读取。'}
$('batchSheet').onchange=()=>inspectBatch()
$('batchDropInvalid').onchange=invalidateMapping
function renderMapping(data){
 batchSpec=data;mapControls=[]
 const table=node('table'),head=node('thead'),th=node('tr'),body=node('tbody')
 for(const text of ['列号','原始表头','示例（仅本机）','对应标准字段','原始单位','映射状态'])th.append(node('th',text))
 head.append(th);table.append(head,body)
 const formatStat=v=>v===null?'—':String(Number(v.toPrecision(6)))
 const groups=new Map()
 for(const [k,v] of Object.entries(data.targets)){
  if(!groups.has(v.group))groups.set(v.group,[])
  groups.get(v.group).push([k,v])
 }
 for(const col of data.columns){
  const tr=node('tr'),select=node('select'),unit=node('select'),encoding=node('select'),status=node('td')
  select.setAttribute('aria-label','第 '+(col.index+1)+' 列对应字段');unit.setAttribute('aria-label','第 '+(col.index+1)+' 列单位')
  select.add(new Option('请选择字段或跳过',''));select.add(new Option('跳过此列','__skip__'))
  for(const [name,values] of groups){
   const g=node('optgroup');g.label=name
   for(const [key,v] of values)g.append(new Option(key+' | '+v.label,key))
   select.append(g)
  }
  select.value=col.protected?'__skip__':col.target||''
  encoding.setAttribute('aria-label','第 '+(col.index+1)+' 列性别编码')
  for(const [value,label] of [['','F/M、女/男（不猜测数字）'],['0F1M','0=女，1=男'],['0M1F','0=男，1=女'],['1F2M','1=女，2=男'],['1M2F','1=男，2=女']])encoding.add(new Option(label,value))
  const hint=node('div');hint.className='unitHint'
  const chooseUnit=(suggested=null)=>{
   const choices=data.targets[select.value]?.units||[]
   unit.replaceChildren(new Option(choices.length?'请选择原始单位':data.targets[select.value]?.fixedUnit?'固定：'+data.targets[select.value].fixedUnit:'不单独填写',''))
   for(const u of choices)unit.append(new Option(u,u))
   if(suggested&&choices.includes(suggested))unit.value=suggested
   unit.disabled=!choices.length
   hint.replaceChildren();encoding.hidden=select.value!=='sex';encoding.value=''
   if(choices.length){
    const h=select.value===col.target?col.unitHint:null
    if(h){
     const message=node('div',h.message)
     message.className=h.status==='candidate'?'mappingResolved':h.status==='conflict'||h.status==='unsupported'?'mappingPending':'dim'
     hint.append(message,node('div','有效 '+h.count+' · 缺失 '+h.missing+' · 异常 '+h.invalid),
       node('div','最小 / 中位 / 最大：'+[h.min,h.median,h.max].map(formatStat).join(' / ')))
    }else{
     hint.append(node('div','手动映射：请按原始记录选择单位。'))
    }
   }
  }
  chooseUnit(col.unit)
  select.onchange=()=>{chooseUnit(select.value===col.target?col.unit:null);invalidateMapping()}
  unit.onchange=invalidateMapping;encoding.onchange=invalidateMapping
  const cell=node('td');cell.append(select)
  const unitCell=node('td');unitCell.append(unit,encoding,hint)
  const example=node('td',col.samples.length?col.samples.join(' / '):'—')
  const title=node('td',col.header||'（空表头）');title.append(node('div',col.note))
  title.lastChild.className='dim'
  tr.append(node('td',col.index+1),title,example,cell,unitCell,status);body.append(tr)
  mapControls.push({column:col,select,unit,encoding,status,chooseUnit})
 }
 $('batchMapping').replaceChildren(table);$('batchMappingCard').hidden=false
 setBatchStage(2);updateBatchButtons()
}
$('batchSkipUnknown').onclick=()=>{
 for(const c of mapControls)if(!c.select.value){c.select.value='__skip__';c.chooseUnit()}
 invalidateMapping()
}
$('batchFillNative').onclick=()=>{
 const candidates=mapControls.filter(c=>c.select.value===c.column.target&&!c.column.declaredUnit&&!c.unit.value&&c.column.unitHint?.status==='candidate'&&batchSpec.targets[c.select.value]?.units.includes(c.column.unitHint.candidate))
 if(!candidates.length){$('batchMapStatus').textContent='没有满足数值量级条件且未确认的单位候选。请核对原始记录后手动选择或跳过。';return}
 const labels=candidates.map(c=>{
  const h=c.column.unitHint
  return c.column.header+' → '+h.candidate+'（'+h.count+' 个有效数值；中位数 '+Number(h.median.toPrecision(6))+'）'
 })
 if(!confirm('以下为整列数值量级提示，不是单位证明；真实异常或单位混用仍可能存在。请先核对原始化验单 / 数据字典。\n'+labels.join('\n')+'\n确认这些列全部实际使用所列原始单位？其余列仍需手动处理。'))return
 for(const c of candidates)c.unit.value=c.column.unitHint.candidate
 invalidateMapping()
}
$('batchDictionaryUnits').onclick=()=>{
 const candidates=mapControls.filter(c=>c.select.value===c.column.target&&!c.column.declaredUnit&&!c.unit.value&&batchSpec.targets[c.select.value]?.units.length&&!(c.column.unitHint?.status==='candidate'&&c.column.unitHint.candidate!==batchSpec.targets[c.select.value].units[0]))
 if(!candidates.length){$('batchMapStatus').textContent='没有可按已核实原始字典填写的列；请手动选择。';return}
 const list=candidates.map(c=>c.column.header+' → '+batchSpec.targets[c.select.value].units[0])
 if(!confirm('本操作不是数值推测。仅当原始化验单或原始数据字典明确证明下列所有列实际采用所列单位时，才可确认。数值提示为其他单位或表头冲突的列仍须单独选择。\\n'+list.join('\\n')+'\\n确认已逐列核实？'))return
 for(const c of candidates)c.unit.value=batchSpec.targets[c.select.value].units[0]
 invalidateMapping()
}
$('batchRestoreMap').onclick=()=>{if(batchSpec){clearPreview();renderMapping(batchSpec)}}
function batchFileInfo(){
 const f=$('batchFile').files[0]
 if(!f)throw Error('请先选择表格。')
 if(f.size>2*1024*1024)throw Error('文件超过 2 MB。')
 const kind=f.name.toLowerCase().split('.').pop()
 if(!['csv','tsv','xlsx'].includes(kind))throw Error('仅支持 CSV、TSV 或 XLSX。')
 const header=Number($('batchHeader').value),sheet=Number($('batchSheet').value||0)
 if(!Number.isInteger(header)||header<1||header>20)throw Error('表头行必须为 1–20 的整数。')
 return {f,kind,header,sheet}
}
async function inspectBatch(){
 if(batchBusy)return
 let info
 try{info=batchFileInfo()}catch(e){$('batchStatus').textContent=e.message;return}
 clearBatch(false,false);batchBusy=true;updateBatchButtons();$('batchStatus').textContent='正在本机识别表头…'
 try{
  const qs=new URLSearchParams({kind:info.kind,mode:'inspect',sheet:info.sheet,header:info.header})
  const res=await fetch('/batch-preview?'+qs,{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:info.f})
  const data=await res.json()
  if(!res.ok||data.error)throw Error(data.error||'读取失败')
  $('batchSheet').replaceChildren(...data.sheets.map((n,i)=>new Option(n,String(i))))
  $('batchSheet').value=String(data.sheet)
  if(data.sheetError){$('batchStatus').textContent=data.sheetError+'。请选择其他工作表或调整表头行。';return}
  renderMapping(data)
  $('batchStatus').textContent='已读取 '+data.columns.length+' 列、'+data.rowCount+' 数据行。请核对字段，未识别列可手动关联或跳过。'
 }catch(e){$('batchStatus').textContent='读取失败：'+e.message}
 finally{batchBusy=false;updateBatchButtons()}
 // A complete explicit schema can be previewed immediately; edits always invalidate it.
 if(batchSpec&&!currentMap().errors.length)await applyBatchMap()
}
$('batchParse').onclick=inspectBatch
function renderReview(){
 initializeBatchPlan()
 syncBatchConditions()
 const plan=readBatchPlan()
 const preview=batchRows.map(r=>{
  if(!r.payload)return {row:r.row,error:r.error,issues:r.issues}
  const e=effectiveBatchPayload(r,plan)
  return {...r,payload:e.payload,issues:[...(r.issues||[]),...e.issues]}
 })
 tableInto($('batchPreview'),['评估','原表行号','检验项目数','所选专项','地区','可用性 / 待补资料'],preview.map(r=>{
  const p=r.payload
  const missing=p?p.modules.filter(m=>m in names).map(m=>{
   const gaps=need[m].filter(k=>k===flags[m]?p.data[k]!=='yes':!(k in p.data))
   return names[m]+'：'+(gaps.length?'待补/确认 '+gaps.map(k=>terms[k]||k).join('、'):'基本输入齐备')
  }):[]
  return ['',r.row,p?Object.keys(p.units).length:'—',p?p.modules.join('|'):'—',p?.data.homeRegion||'未知',r.error||[...missing,...(r.issues||[])].join('；')||'常规检测待核对']
 }))
 const checks=$('batchPreview').querySelectorAll('tbody tr')
 batchRows.forEach((r,i)=>{
  const box=node('input');box.type='checkbox';box.checked=!!r.payload&&!r.skip;box.dataset.batchControl=r.payload?'row':'invalid';box.setAttribute('aria-label','评估原表第 '+r.row+' 行')
  box.onchange=()=>{r.skip=!box.checked;batchPlanChanged()}
  checks[i].cells[0].append(box)
 })
 rowDetails($('batchPreview'),preview)
 const good=batchRows.filter(r=>r.payload).length,warn=batchRows.filter(r=>r.payload&&r.issues?.length).length
 const active=batchRows.filter(r=>r.payload&&!r.skip).length
 $('batchReviewStatus').textContent=['将评估 '+active+' / '+batchRows.length+' 行',good>active?'跳过 '+(good-active)+' 行':'',good<batchRows.length?(batchRows.length-good)+' 行不可评估':'',warn?warn+' 行有缺失处理提示':''].filter(Boolean).join('　·　')
 updateBatchPlanSummary();renderBatchRowEditor()
 $('batchReviewCard').hidden=false;setBatchStage(3)
}
async function applyBatchMap(){
 if(batchBusy||!batchSpec)return
 const state=currentMap()
 if(state.errors.length){updateBatchButtons();return}
 let info
 try{info=batchFileInfo()}catch(e){$('batchMapStatus').textContent=e.message;return}
 if(info.header!==batchSpec.headerRow||info.sheet!==batchSpec.sheet){$('batchMapStatus').textContent='请重新读取指定工作表和表头。';return}
 clearPreview();batchBusy=true;updateBatchButtons();$('batchMapStatus').textContent='正在按映射解析…'
 try{
  const qs=new URLSearchParams({kind:info.kind,mode:'mapped',sheet:info.sheet,header:info.header,drop:$('batchDropInvalid').checked?1:0})
  const headers={'Content-Type':'application/octet-stream'}
  headers['X-Batch-Mapping']=encodeURIComponent(JSON.stringify(state.mapping))
  const res=await fetch('/batch-preview?'+qs,{method:'POST',headers,body:info.f})
  const data=await res.json()
  if(!res.ok||data.error)throw Error(data.error||'解析失败')
  batchRows=data.rows
  renderReview()
 }catch(e){$('batchMapStatus').textContent='映射失败：'+e.message;setBatchStage(2);return}
 finally{batchBusy=false;const msg=$('batchMapStatus').textContent;updateBatchButtons();if(msg.startsWith('映射失败'))$('batchMapStatus').textContent=msg}
}
$('batchApply').onclick=applyBatchMap
$('batchTemplate').onclick=()=>{
 downloadLocal('MedEvidence-synthetic.csv','\uFEFFage,sex,homeRegion,HB0[g/L],lo:HB0,hi:HB0,neu[10^9/L],modules\n42,F,cn,115,120,150,1.8,R\n56,M,jp,140,130,170,2.2,R\n','text/csv;charset=utf-8')
}
$('batchSchema').onclick=()=>{
 if(!fields||!rules)return
 const rows=[['column','description'],...fields.map(([k,n,u])=>[k+'['+u+']',n]),...fields.flatMap(([k])=>[['lo:'+k,'同单位下限'],['hi:'+k,'同单位上限']]),...Object.entries({age:'整数周岁',sex:'F|M',Perianal:'0|1',ifx:'yes|no',renal:'yes|no',hb:'yes|no',liver:'yes|no',altitude:'m',sbp:'mmHg',dbp:'mmHg',waist:'cm',uacr:'mg/g',ogtt:'mmol/L',bpRx:'yes|no',smoke:'yes|no',dm:'no|treated|untreated',homeRegion:'长期生活地区代码，如 cn、us、jp',careRegion:'长期肾病管理地区代码',tgRx:'yes|no',hdlRx:'yes|no',proteinuria:'yes|no',exercise:'yes|no',lipidFasting:'yes|no',ldlMethod:'direct|calculated',waistStandard:'us|europid|asian',regionalCvd:'yes 表示已确认对应研究全部条件',regionalHisayama:'yes 表示已确认久山町全部条件',regionalMets:'yes 表示已确认对应标准全部条件',regionalLipids:'yes 表示已确认对应参考标准全部条件',modules:'R 或 I|K|L|H，按需选择',checked:'已确认适用条件的联合分析 ID，以 | 分隔',excluded:'明确排除的联合研究 ID，以 | 分隔'}),...rules.filter(r=>r.gate).map(r=>['checked='+r.id,r.title+'：'+r.gate]),...Object.entries(regionalSpec.gates).map(([k,v])=>[k+'=yes',v])]
 downloadLocal('MedEvidence-fields.csv','\uFEFF'+rows.map(r=>r.map(csvCell).join(',')).join('\r\n'),'text/csv;charset=utf-8')
}
function batchSummary(row,showDeviation=true){
 const o=row.result
 const n=(v,p=2)=>typeof v==='number'?v.toFixed(p):'—'
 const reg=o?.regional?.map(r=>r.title+'：'+r.summary).join('；')||'—'
 const combined=o?.combined?.map(r=>(rules?.find(x=>x.id===r.id)?.title||r.id)+(r.value?'：'+r.value+' '+(r.band||''):'：'+(r.summary||r.doctor||'已出结果'))).join('；')||'—'
 return [row.row,showDeviation?statusForBatch(row):batchBaseStatus(row),o?.results?.I?n(100*o.results.I.prob)+'%':'—',o?.results?.I?(o.results.I.positive?'预测愈合':'预测未愈合'):'—',
  o?.results?.K?n(o.results.K[0],1)+' · '+o.results.K[2]:'—',o?.results?.L?n(o.results.L[0],3)+' · '+(level[o.results.L[1]]||o.results.L[1]):'—',level[o?.results?.H]||o?.results?.H||'—',
  reg,combined,o?.notes?.length??'—',batchReasons(row,showDeviation).join('；')||'—']
}
function batchReasons(row,showDeviation=true){
 const o=row.result
 if(row.error)return [row.error]
 return [...(showDeviation?batchDeviations(o):[]),...(o?.researchOnly?[o.disclaimer,...(o.clips?.length?['固定预处理截断：'+o.clips.join('、')]:[])]:[]),...Object.entries(o?.blocked||{}).map(([k,v])=>(showDeviation?({I:'IFX',K:'eGFR',H:'Hb',L:'FIB-4'}[k]||k):k)+'：'+v),...(o?.pending||[]),...(o?.problems||[]),...(row.issues||[])].filter(Boolean)
}
const batchHeads=['原表行号','状态','IFX 第52周黏膜愈合概率','IFX 分类（阈值 0.57）','eGFR mL/min/1.73m²','FIB-4','Hb分级','地区模型/标准（含终点）','联合分析','参考范围标记数','待核对/原因']
function batchDeviations(o){
 if(!o?.results?.I)return []
 const notes=(o.coverage||[]).map(x=>{
  const unit=fields.find(f=>f[0]===x.id)?.[2]||''
  const fmt=v=>Number(v.toPrecision(6))
  return (terms[x.id]||x.id)+' '+fmt(x.value)+' → '+fmt(x.used)+' '+unit+
   '（'+(x.outside?'超开发范围，':'')+'截断差值 '+fmt(Math.abs(x.value-x.used))+'）'
 })
 const d=o.domain
 if(rareDomain(d))notes.push('输入组合偏离：5 近邻 P'+d.knn.toFixed(1)+'，收缩马氏 P'+d.mahal.toFixed(1))
 return notes
}
function batchTableData(rows){
 const used=new Set([0,1,9,10])
 for(const r of rows){
  const o=r.result
  for(const [k,col] of Object.entries({I:2,K:4,L:5,H:6})){
   if(r.payload?.modules?.includes(k)||o?.results?.[k]!=null||o?.blocked?.[k]){
    used.add(col);if(k==='I')used.add(3)
   }
  }
  if(o?.regional?.length)used.add(7)
  if(o?.combined?.length||o?.pending?.length)used.add(8)
 }
 return [batchHeads,...rows.map(r=>batchSummary(r))].map(row=>row.filter((_,i)=>used.has(i)))
}
// Keep full headings and reasons for downloads. Only fold the on-screen list.
function batchReasonCell(cell,items){
 if(!items.length)return
 const list=node('div');list.className='batchReasons'
 const first=node('span',items[0])
 list.append(first)
 if(items.length>1){
  const toggle=node('button'),more=node('div')
  more.hidden=true;more.append(...items.slice(1).map(text=>node('div',text)))
  toggle.type='button';toggle.className='reasonToggle'
  function sync(){
   toggle.textContent=more.hidden?'⌄ +'+(items.length-1):'⌃'
   toggle.setAttribute('aria-expanded',String(!more.hidden))
   toggle.setAttribute('aria-label',more.hidden?'展开其余 '+(items.length-1)+' 条原因':'收起原因')
  }
  toggle.onclick=e=>{if(e.detail>1)return;more.hidden=!more.hidden;sync()}
  sync();list.append(toggle,more)
 }
 cell.replaceChildren(list)
}
function renderBatchTable(target,rows,editable){
 const [heads,...values]=batchTableData(rows)
 const short=['行号','状态','IFX 概率','IFX 分类','eGFR','FIB-4','Hb 分级','地区研究','联合分析','超范围','待核对原因']
 tableInto(target,heads.map(h=>short[batchHeads.indexOf(h)]),values)
 target.querySelectorAll('thead th').forEach((th,i)=>th.title=heads[i])
 const trs=target.querySelectorAll('tbody tr')
 rows.forEach((r,i)=>{
  batchReasonCell(trs[i].cells[heads.length-1],batchReasons(r))
  for(const j of [7,8]){
   const index=heads.indexOf(batchHeads[j])
   if(index>=0&&values[i][index]!=='—'){
    const cell=trs[i].cells[index],fold=node('details')
    fold.append(node('summary',(j===7?r.result.regional:r.result.combined).length+' 项'),node('div',values[i][index]))
    cell.replaceChildren(fold)
   }
  }
  if(!batchDeviations(r.result).length){
   if(batchBaseStatus(r).startsWith('完成 ·'))trs[i].cells[1].textContent='部分待核对'
   return
  }
  const tr=trs[i],cell=tr.cells[1]
  function update(){
   tr.classList.toggle('batchDeviation',!r.deviationTrusted)
   cell.textContent=r.deviationTrusted?(batchBaseStatus(r)==='完成'?'已信任':'另有待核对'):'偏离待核对'
   if(!editable)return
   tr.tabIndex=0
   tr.title=r.deviationTrusted?'双击或按 Enter 撤销信任':'双击或按 Enter 信任本行'
  }
  function toggleTrust(){
   r.deviationTrusted=!r.deviationTrusted
   update()
   batchResultCoverage()
   details.querySelector('select')?.onchange()
  }
  if(editable){
   // Expanding a reason can move the control between the two clicks.
   let startedOnControl=false
   const onControl=e=>!!e.target.closest('button,summary,a,input,select')
   tr.onmousedown=e=>{if(e.detail===1)startedOnControl=onControl(e)}
   tr.ondblclick=e=>{
    if(startedOnControl||onControl(e))return
    toggleTrust()
   }
   tr.onkeydown=e=>{
    if(e.target===tr&&e.key==='Enter'&&!e.repeat)toggleTrust()
   }
  }
  update()
 })
 const details=node('details')
 if(editable){
  details.append(node('summary','查看完整行数据 / 结果'))
  rowDetails(details,rows);target.append(details)
 }
}
function statusForBatch(row){
 const status=batchBaseStatus(row)
 return batchDeviations(row.result).length?status+(row.deviationTrusted?' · 偏离已信任':' · 偏离待核对'):status
}
function batchBaseStatus(row){
 if(row.error)return row.skip?'用户跳过':'失败 / 未评估'
 const o=row.result
 if(o?.researchOnly)return '仅科研回放 · '+(o.clips?.length?'含固定预处理截断':'完成')
 if(row.issues?.length||o.problems?.length||Object.keys(o.blocked||{}).length||o.pending?.length||o.regional?.some(x=>x.status!=='ok'))return '完成 · 有待核对或未适用模块'
 return '完成'
}
function renderBatchDetails(){
 const root=$('batchDetail');root.replaceChildren()
 const valid=batchOutput.filter(r=>r.result)
 if(!valid.length)return
 const detail=node('details');detail.className='card'
 const title=node('summary','查看逐例完整报告（与单例评估相同）'),label=node('label','原表行号'),select=node('select'),doctor=node('button','医生版'),patient=node('button','患者版'),out=node('div')
 valid.forEach(r=>select.add(new Option('第 '+r.row+' 行',String(r.row))))
 label.append(select);detail.append(title,label,doctor,patient,out);root.append(detail)
 let patientView=false
 const show=()=>{
  const r=valid.find(r=>String(r.row)===select.value)
  try{out.innerHTML=renderBatchAssessment(r.payload,r.result,patientView)}catch(e){out.textContent='无法显示详细报告，请查看该行完整 JSON。'}
 }
 select.onchange=show;doctor.onclick=()=>{patientView=false;show()};patient.onclick=()=>{patientView=true;show()}
 detail.ontoggle=()=>{if(detail.open)show()}
}
$('batchRun').onclick=async()=>{
 if(!$('batchConfirmed').checked||batchBusy)return
 const plan=readBatchPlan()
 if(plan.invalid.length)return
 resetValidation();batchBusy=true;batchOutput=[];$('batchResults').replaceChildren();$('batchDetail').replaceChildren();$('batchResultCoverage').replaceChildren();updateBatchButtons();$('batchResultsCard').hidden=false;setBatchStage(4)
 for(const r of batchRows){
  $('batchProgress').textContent='正在评估 '+(batchOutput.length+1)+' / '+batchRows.length
  if(r.skip){batchOutput.push({row:r.row,skip:true,error:'用户跳过本行'});continue}
  if(r.error){batchOutput.push({row:r.row,error:r.error,issues:r.issues});continue}
  const eff=effectiveBatchPayload(r,plan),payload={...eff.payload,confirmed:true}
  const issues=[...(r.issues||[]),...eff.issues]
  try{
   const res=await fetch('/batch-evaluate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
   const data=await res.json()
   if(!res.ok||data.error)throw Error(data.error||'评估失败')
   batchOutput.push({row:r.row,payload,result:data,issues})
  }catch(e){batchOutput.push({row:r.row,payload,error:e.message,issues})}
 }
 renderBatchTable($('batchResults'),batchOutput,true)
 batchResultCoverage();renderBatchDetails();resetValidation(true)
 $('batchProgress').textContent=batchOutput.some(r=>batchDeviations(r.result).length)?'黄色文字表示 IFX 输入偏离。双击该行信任，再次双击撤销。原因和预测值保持不变。':''
 batchBusy=false;updateBatchButtons()
}
function batchArchive(){return {version:workspaceVersion,kind:'batch',date:new Date().toISOString(),records:batchOutput}}
$('batchExportCsv').onclick=()=>{if(confirm('导出含研究评估结果的明文 CSV？请仅保存至授权位置。')){const cell=v=>csvCell(/^[=+@-]/.test(String(v))?"'"+v:v);downloadLocal('MedEvidence-batch-summary.csv','\uFEFF'+batchTableData(batchOutput).map(r=>r.map(cell).join(',')).join('\r\n'),'text/csv;charset=utf-8')}}
$('batchExport').onclick=()=>{if(confirm('导出包含原始检验值的明文 JSON？请仅保存至授权位置。'))downloadLocal('MedEvidence-batch.json',JSON.stringify(batchArchive(),null,2))}
$('batchSave').onclick=()=>{if(batchOutput.length){page('history');setPending(batchArchive())}}
function setPending(data){
 archivePending=JSON.parse(JSON.stringify(data))
 $('historyConsent').checked=false
 $('historyCommit').disabled=true
 $('historySaveForm').hidden=false;$('historyPassword').value='';$('historyPassword').focus()
 $('historyStatus').textContent=''
 $('pendingTitle').textContent='待保存：'+(data.kind==='batch'?'批量 '+data.records.length+' 行':'单例评估')+'。请输入归档口令并确认。'
}
$('historySaveSingle').onclick=()=>{
 if(!result||!snapshot){$('historyStatus').textContent='当前没有有效单例结果。';return}
 setPending({version:workspaceVersion,kind:'single',date:new Date().toISOString(),synthetic:example,snapshot,result})
}
function b64(bytes){
 let s='';for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192))
 return btoa(s)
}
function unb64(s){return Uint8Array.from(atob(s),x=>x.charCodeAt(0))}
async function archiveKey(pass,salt){
 const raw=await crypto.subtle.importKey('raw',enc.encode(pass),'PBKDF2',false,['deriveKey'])
 return crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',iterations:600000,salt},raw,{name:'AES-GCM',length:256},false,['encrypt','decrypt'])
}
function cancelArchive(){
 archivePending=null;$('historySaveForm').hidden=true
 $('historyPassword').value='';$('historyConsent').checked=false;$('historyCommit').disabled=true
 $('pendingTitle').textContent=''
}
$('cancelArchive').onclick=()=>{historyEpoch++;cancelArchive();$('historyStatus').textContent=''}
function lockHistory(){
 historyEpoch++
 dropVisits();clearTrend();archiveOpen=null;cancelArchive()
 $('restorePassword').value='';$('restoreStatus').textContent=''
 $('historyReadout').hidden=true;$('historyRaw').open=false
 for(const input of all('#historyList input'))input.value=''
 for(const status of all('#historyList [role=status]'))status.textContent=''
 $('historySummary').replaceChildren();$('historySummary').hidden=true
 $('historyDetail').textContent='';$('historyDetail').hidden=true
 $('historyPassword').value='';$('historyDownload').hidden=true
 $('historyConsent').checked=false;$('historyCommit').disabled=true
 $('historyStatus').textContent=''
}
$('historyLock').onclick=lockHistory
$('historyConsent').onchange=()=>$('historyCommit').disabled=!archivePending||!$('historyConsent').checked
$('historyCommit').onclick=async()=>{
 const pending=archivePending,pass=$('historyPassword').value,epoch=historyEpoch
 if(!pending||!$('historyConsent').checked)return
 if(pass.length<12){$('historyStatus').textContent='口令至少12字符，建议使用长且独立的口令。';return}
 $('historyCommit').disabled=true
 try{
  const salt=crypto.getRandomValues(new Uint8Array(16)),iv=crypto.getRandomValues(new Uint8Array(12)),key=await archiveKey(pass,salt)
  const cipher=await crypto.subtle.encrypt({name:'AES-GCM',iv},key,enc.encode(JSON.stringify(pending)))
  if(epoch!==historyEpoch)return
  const record={version:1,date:pending.date,kind:pending.kind,salt:b64(salt),iv:b64(iv),cipher:b64(new Uint8Array(cipher))}
  localStorage.setItem(archivePrefix+crypto.randomUUID(),JSON.stringify(record))
  cancelArchive()
  renderHistory();$('historyStatus').textContent='已加密保存；口令已清除。'
 }catch{$('historyStatus').textContent='保存失败：浏览器存储空间不足或本地加密不可用。没有保存明文。'}
 finally{if(epoch===historyEpoch)$('historyCommit').disabled=!archivePending||!$('historyConsent').checked}
}
function renderHistory(){
 const list=$('historyList');list.replaceChildren()
 $('historySaveSingle').disabled=!result||!snapshot
 let records=[]
 try{for(let i=0;i<localStorage.length;i++){const key=localStorage.key(i);if(key?.startsWith(archivePrefix)){try{records.push([key,JSON.parse(localStorage.getItem(key))])}catch{records.push([key,null])}}}}
 catch{list.textContent='浏览器存储不可用。';return}
 records.sort((a,b)=>String(b[1]?.date).localeCompare(String(a[1]?.date)))
 if(!records.length){list.textContent='尚无加密归档。';return}
 for(const [id,r] of records){
  const line=node('div');line.className='historyRow'
  const stamp=r?new Date(r.date).toLocaleString():'无法读取的记录'
  line.append(node('span',stamp+' · '+(r?.kind==='single'?'单例评估':r?.kind==='batch'?'批量评估':'未知')))
  const open=node('button','解密查看'),del=node('button','删除')
  const passBox=node('input'),feedback=node('div')
  feedback.setAttribute('role','status')
  passBox.type='password';passBox.autocomplete='off';passBox.maxLength=256
  passBox.placeholder='输入原口令';passBox.setAttribute('aria-label',stamp+' 的归档口令')
  passBox.disabled=r?.version!==1
  passBox.onkeydown=e=>{if(e.key==='Enter'&&!e.repeat)open.click()}
  open.disabled=r?.version!==1
  open.onclick=async()=>{
   const pass=passBox.value,epoch=++historyEpoch
   $('historyReadout').hidden=true;$('historyRaw').open=false
   for(const status of all('#historyList [role=status]'))status.textContent=''
   clearTrend();archiveOpen=null;$('historySummary').hidden=true;$('historySummary').replaceChildren();$('historyDetail').hidden=true;$('historyDetail').textContent='';$('historyDownload').hidden=true
   passBox.value=''
   if(!pass){feedback.textContent='请输入归档口令。';return}
   try{
    const key=await archiveKey(pass,unb64(r.salt))
    const raw=await crypto.subtle.decrypt({name:'AES-GCM',iv:unb64(r.iv)},key,unb64(r.cipher))
    if(epoch!==historyEpoch)return
    archiveOpen=JSON.parse(dec.decode(raw));$('historyDetail').textContent=JSON.stringify(archiveOpen,null,2)
    const records=archiveOpen.kind==='batch'?archiveOpen.records:[{row:1,payload:archiveOpen.snapshot,result:archiveOpen.result}]
    $('historySummary').classList.toggle('batchHistory',archiveOpen.kind==='batch')
    if(archiveOpen.kind==='batch')renderBatchTable($('historySummary'),records,false)
    else tableInto($('historySummary'),batchHeads,records.map(r=>batchSummary(r,false)))
    $('historyReadout').hidden=false;$('historySummary').hidden=false;prepareTrend()
    $('historyDetail').hidden=false;$('historyDownload').hidden=false;feedback.textContent='只读历史 · 计算版本 '+archiveOpen.version+' · 不代表当前结果。'
   }catch{if(epoch===historyEpoch)feedback.textContent='解密失败：口令不正确或记录已损坏。'}
  }
  del.onclick=()=>{if(confirm('永久删除此浏览器内的加密记录？')){localStorage.removeItem(id);lockHistory();renderHistory()}}
  const backup=node('button','备份密文')
  backup.disabled=!r
  backup.onclick=()=>downloadLocal('MedEvidence-backup-'+id.slice(-8)+'.json',JSON.stringify(r))
  line.append(passBox,open,backup,del,feedback);list.append(line)
 }
}
$('historyDownload').onclick=()=>{if(archiveOpen&&confirm('下载解密后的明文检验数据？请仅保存至授权位置。'))downloadLocal('MedEvidence-history.json',JSON.stringify(archiveOpen,null,2))}
updateBatchButtons()
