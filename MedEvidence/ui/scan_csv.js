// Page-bound review sheet. Reviewed rows enter staging, never the evaluator.
const scanCsvHeaders=['项目','中文名称','结果','单位','参考下限','参考上限','复核','提示','页码','行号','来源码']
let scanCsvSource='',scanCsvPage=0,scanCsvSlope=0,scanCsvRevision=0
function resetScanCsv(){
 document.querySelector('.scanReview').append($('scanFinish'))
 scanCsvRevision++
 scanCsvSource='';scanCsvSlope=0;scanCsvPage=0
 $('scanCsvFile').value='';$('scanCsvStatus').textContent=''
 $('scanCsvPanel').hidden=true
}
function prepareScanCsv(data){
 scanCsvSource=data.source;scanCsvPage=data.page;scanCsvSlope=data.slope||0
 $('scanCsvPanel').hidden=!staged.length
 $('scanCsvPage').textContent='第 '+data.page+' 页 · '+staged.length+' 行'+(scanCsvSlope?' · 已校正倾斜，请核对行位置':'')
}
function scanFileSave(name,rows){
 if(!confirm('将下载含检验结果的明文 CSV，请仅保存至授权位置。'))return
 const content=rows.map(row=>row.map(x=>csvCell(x??'')).join(',')).join('\r\n')
 downloadLocal('MedEvidence-'+name+'-'+scanCsvSource.slice(-6)+'-p'+scanCsvPage+'.csv','\uFEFF'+content,'text/csv;charset=utf-8')
}
function scanDraftRows(){
 return staged.map((r,i)=>{
  const alerts=[...r.warnings]
  if(!blankTarget(r.key))alerts.push('表单已有记录')
  if(!r.interval)alerts.push('区间未核实')
  if(r.manual||r.changed)alerts.push(r.manual?'人工补录':'人工修正')
  const status=r.ignored?'跳过':r.check.checked?(r.refCheck?.checked?'已核对':'仅数值'):'待核对'
  const unsafe=r.warnings.some(w=>/行归属|列对齐|行对齐/.test(w))
  return [terms[r.key],fields.find(x=>x[0]===r.key)[1],unsafe?'':r.value||r.draft||'',r.unit||'',
   r.interval?.[0]??'',r.interval?.[1]??'',status,alerts.join('；'),scanCsvPage,i+1,scanCsvSource]
 })
}
$('scanDraft').onclick=()=>scanFileSave('待复核',[scanCsvHeaders,...scanDraftRows()])
$('scanPick').onclick=()=>$('scanCsvFile').click()

function validateScanSheet(data){
 if(JSON.stringify(data.header)!==JSON.stringify(scanCsvHeaders))throw Error('请保留复核表的原始列名和顺序。')
 if(data.rows.length!==staged.length)throw Error('行数不同。请保留所有原行，不需要的项目填“跳过”。')
 const seen=new Set(),updates=[]
 for(const [i,raw] of data.rows.entries()){
  const fail=msg=>{throw Error('CSV 第 '+(i+2)+' 行：'+msg)}
  if(raw.length!==scanCsvHeaders.length)fail('列数不符。')
  const [abbr,name,v,u,a,b,status,,page,id,source]=raw.map(x=>x.trim())
  if(page!==String(scanCsvPage)||source!==scanCsvSource)fail('请重新识别生成这份 CSV 的原文件和页码。')
  if(!/^[1-9]\d*$/.test(id)||seen.has(id)||!staged[Number(id)-1])fail('行号不符或重复。')
  seen.add(id)
  const r=staged[Number(id)-1],k=r.key
  const field=fields.find(x=>x[0]===k)
  if(abbr!==terms[k]||name!==field[1])fail('项目与原行不符。请整行排序，勿改单列。')
  if(['','待核对','跳过'].includes(status)){
   updates.push({r,status});continue
  }
  if(!['已核对','仅数值'].includes(status))fail('复核列请填已核对、仅数值、跳过或待核对。')
  if(!blankTarget(k))fail(abbr+' 表单已有值或区间，请跳过。')
  if(r.original.warnings.some(w=>/限定符|同项重复|行归属/.test(w)))fail(abbr+' 有限定符、重复项或行归属不明，请跳过并另核原单。')
  const units=$('unit'+k)?Array.from($('unit'+k).options,x=>x.value):[field[2]]
  const unit=units.find(x=>x.replaceAll('µ','μ')===u.replaceAll('µ','μ'))
  if(!unit)fail(abbr+' 原单位须为 '+units.join(' 或 ')+'。')
  const valid=x=>/^\d+(\.\d+)?$/.test(x)&&Number(x)<=1e7
  if(!valid(v)||(unit==='%'&&Number(v)>100)||(+v===0&&['HB0','ALB0','Cr0','Ca0','PLT0','alt'].includes(k)))fail(abbr+' 请填明确数值，不能填公式或限定符。')
  if(status==='已核对'&&((a&&!valid(a))||(b&&!valid(b))||(a&&b&&+a>=+b)))fail(abbr+' 请核对参考区间。')
  const interval=status==='已核对'&&(a||b)?[a||null,b||null]:null
  if(interval&&unit!==r.unit&&r.interval&&interval.every((x,j)=>x===r.interval[j]))fail('单位已变化，请重新核对区间或选“仅数值”。')
  updates.push({r,status,values:{unit,value:v,interval,warnings:[]}})
 }
 if(!updates.some(x=>x.values))throw Error('没有标记已核对或仅数值的项目。请先在 CSV 的复核列标记。')
 return updates
}
$('scanCsvFile').onchange=async()=>{
 const input=$('scanCsvFile'),file=input.files[0]
 input.value=''
 if(!file||editingScan||!staged.length)return
 const revision=++scanCsvRevision
 $('sameCase').checked=false;reviewSelection()
 $('scanCsvStatus').textContent='正在本机核对复核表…'
 try{
  if(file.size>2*1024*1024)throw Error('CSV 文件超过 2 MB。')
  const res=await fetch('/scan-review',{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:file})
  const data=await res.json()
  if(revision!==scanCsvRevision)return
  if(data.error)throw Error(data.error)
  const updates=validateScanSheet(data)
  if(!confirm('将按 CSV 更新本页复核选择，已核对 '+updates.filter(x=>x.values).length+' 项。未标记项不写入。确认继续？')){
   $('scanCsvStatus').textContent='已取消导入。';return
  }
  activeScan=null;$('locator').hidden=true;scanFilter='all'
  for(const {r,status,values} of updates){
   r.ignored=status==='跳过'
   if(values){
    r.changed=r.changed||!!r.warnings.length||r.value!==values.value||r.unit!==values.unit||JSON.stringify(r.interval)!==JSON.stringify(values.interval)
    Object.assign(r,values,{fromCsv:true})
   }
   drawScanRow(r)
   if(values){
    r.check.checked=true
    if(r.refCheck){r.refCheck.disabled=false;r.refCheck.checked=true}
   }
  }
  scanChanged()
  $('scanCsvPanel').append($('scanFinish'))
  $('scanCsvStatus').textContent='已载入 '+updates.filter(x=>x.values).length+' 项。请确认同一患者和批次，再写入表单或导出批量检测 CSV。'
 }catch(e){
  if(revision===scanCsvRevision)$('scanCsvStatus').textContent='未导入，保留原有候选。'+e.message
 }
}
$('scanWide').onclick=()=>{
 const rows=staged.filter(r=>r.check.checked)
 if(editingScan||!$('sameCase').checked||!rows.length||rows.some(r=>!canWrite(r)))return
 const headers=[],values=[]
 for(const r of rows){
  headers.push(r.key+'['+r.unit+']');values.push(r.value)
  if(r.refCheck?.checked)r.interval.forEach((x,i)=>{
   if(x!=null){headers.push((i?'hi:':'lo:')+r.key);values.push(x)}
  })
 }
 scanFileSave('批量检测',[headers,values])
}
