// OCR review state is local to the current page. Never archive the source image.
let scanFilter='all',editingScan=false,activeScan=null
const importedScans=new Map()
$('case').addEventListener('reset',()=>importedScans.clear())
function scanTrace(){
 const entries=[...importedScans].filter(([k])=>$(k).value!=='')
 return entries.length?{scanImports:Object.fromEntries(entries)}:{}
}
function scanRecord(r){
 return {value:r.value,...(r.draft&&!r.value?{draft:r.draft}:{}),unit:r.unit,interval:r.interval?[...r.interval]:null,warnings:[...r.warnings]}
}
function blankTarget(key){
 return !$(key).value&&!$('lo'+key).value&&!$('hi'+key).value
}
function scanState(r){
 if(r.ignored)return 'ignored'
 if(r.check.disabled)return 'blocked'
 return r.check.checked?'done':'pending'
}
function focusScan(r){
 activeScan=r
 for(const line of staged){
  line.el.classList.toggle('scanActive',line===r)
  line.crop.hidden=true
  line.crop.replaceChildren()
 }
 if(r.manual){$('locator').hidden=true;return}
 locate(r)
 const image=$('original')
 if(!image.complete||!image.naturalWidth)return
 const left=r.left||0,right=r.right||1
 const w=(right-left)*image.naturalWidth,h=(r.bottom-r.top)*image.naturalHeight
 // Overlap the two strips so a value at the midpoint stays legible.
 for(const offset of [0,0.39]){
  const canvas=node('canvas')
  canvas.width=Math.ceil(w*.61);canvas.height=Math.ceil(h)
  canvas.setAttribute('aria-label',terms[r.key]+(offset?' 原行右半段':' 原行左半段'))
  const ctx=canvas.getContext('2d')
  ctx.setTransform(1,-scanCsvSlope,0,1,-left*image.naturalWidth-w*offset,scanCsvSlope*image.naturalWidth/2-r.top*image.naturalHeight)
  ctx.drawImage(image,0,0)
  r.crop.append(canvas)
 }
 r.crop.hidden=false
}
$('original').onload=()=>{if(activeScan)focusScan(activeScan)}
function reviewSelection(){
 const counts={done:0,pending:0,ignored:0,blocked:0}
 let visible=0
 for(const r of staged){
  const state=scanState(r)
  counts[state]++
  const completing=scanFilter==='pending'&&r===activeScan&&state==='done'&&r.refCheck&&!r.refCheck.checked
  r.el.hidden=scanFilter!=='all'&&scanFilter!==state&&!completing
  if(!r.el.hidden)visible++
  r.el.dataset.state=state
 }
 for(const b of all('.scanFilters button'))b.setAttribute('aria-pressed',String(b.dataset.filter===scanFilter))
 $('scanProgress').textContent='共 '+staged.length+' 项　已确认 '+counts.done+'　待确认 '+counts.pending+'　需处理 '+counts.blocked+'　已忽略 '+counts.ignored
 $('scanEmpty').hidden=visible>0
 $('sameCase').disabled=editingScan||!counts.done
 $('applyScan').disabled=editingScan||!counts.done||!$('sameCase').checked
 $('scanWide').disabled=$('applyScan').disabled
 $('scanDraft').disabled=$('scanPick').disabled=editingScan||!staged.length
 const refs=staged.filter(r=>r.check.checked&&r.refCheck?.checked).length
 $('scanHint').textContent='将写入 '+counts.done+' 项结果和 '+refs+' 个区间。写入后请在表单再次确认。'
}
for(const b of all('.scanFilters button'))b.onclick=()=>{scanFilter=b.dataset.filter;reviewSelection()}
function scanChanged(){
 scanCsvRevision++
 $('sameCase').checked=false
 reviewSelection()
}
function checkLabel(text,input){
 const label=node('label')
 label.append(input,document.createTextNode(' '+text))
 return label
}
function drawScanRow(r){
 const title=terms[r.key],line=r.el
 line.replaceChildren()
 const head=node('div'),btn=node('button',title+(r.manual?'':' ↗'))
 btn.onclick=()=>{focusScan(r);reviewSelection()}
 head.className='scanLineHead'
 const existing=!blankTarget(r.key)
 const blocked=r.warnings.length||existing
 const status=node('span',existing?'表单已有记录，不覆盖':r.warnings.length?r.warnings.join(' · '):r.value+' '+r.unit)
 if(blocked)status.className='warn'
 head.append(btn,status)
 const actions=node('div');actions.className='scanLineActions'
 const box=node('input');box.type='checkbox';box.disabled=!!blocked||r.ignored
 box.setAttribute('aria-label','确认 '+title);r.check=box
 r.refCheck=null
 actions.append(checkLabel('数值',box))
 if(r.interval&&!blocked){
  const ref=node('input');ref.type='checkbox';ref.disabled=true;r.refCheck=ref
  ref.setAttribute('aria-label','核对区间 '+title)
  actions.append(checkLabel('区间 '+r.interval.map(x=>x??'—').join(' – '),ref))
  ref.onchange=()=>{focusScan(r);scanChanged()}
 }else if(!blocked)actions.append(node('small','区间未核实'))
 box.onchange=()=>{
  if(r.refCheck){r.refCheck.disabled=!box.checked;if(!box.checked)r.refCheck.checked=false}
  focusScan(r);scanChanged()
 }
 if(!existing&&!r.ignored&&!r.warnings.some(t=>/限定符|同项重复|行归属/.test(t))){
  const edit=node('button',blocked?'手动填写':'修正')
  edit.onclick=()=>openScanEditor(r);actions.append(edit)
 }
 const ignore=node('button',r.ignored?'恢复':'忽略')
 ignore.onclick=()=>{
  r.ignored=!r.ignored
  if(activeScan===r){activeScan=null;$('locator').hidden=true}
  drawScanRow(r);scanChanged()
 }
 actions.append(ignore)
 r.crop=node('div');r.crop.className='scanCrop';r.crop.hidden=true
 line.append(head,r.crop)
 if(r.changed||r.manual){
  const o=r.original
  line.append(node('small',r.manual?'人工补录':('人工修正 · 原识别 '+(o.warnings.join('、')||[o.value,o.unit,o.interval?.join(' – ')].filter(Boolean).join(' ')))))
 }
 line.append(actions)
}
function addScanRow(r){
 r.el=node('div');r.el.className='line scanLine'
 r.original=scanRecord(r);r.ignored=false
 $('candidates').append(r.el)
 drawScanRow(r)
}
function closeScanEditor(){
 editingScan=false
 $('scanEditor').replaceChildren();$('scanEditor').hidden=true
 $('scanAdd').disabled=false
 $('candidates').inert=false
 for(const b of all('.scanFilters button'))b.disabled=false
}
$('scanAdd').onclick=()=>openScanEditor(null)
function openScanEditor(r){
 const root=$('scanEditor')
 editingScan=true
 $('scanAdd').disabled=true
 $('candidates').inert=true
 for(const b of all('.scanFilters button'))b.disabled=true
 scanChanged()
 root.hidden=false
 root.replaceChildren(node('h3',r?'核对并修正 '+terms[r.key]:'补录未识别项目'))
 if(r){
  focusScan(r)
  if(!r.crop.hidden)root.append(r.crop)
 }
 const pick=node('select'),unit=node('select'),value=node('input'),lo=node('input'),hi=node('input')
 pick.add(new Option('选择项目',''))
 for(const [key,name] of fields){
  if(r?key===r.key:blankTarget(key)&&!staged.some(x=>x.key===key))pick.add(new Option(terms[key]+' · '+name,key))
 }
 pick.value=r?.key||'';pick.disabled=!!r
 function units(){
  unit.replaceChildren(new Option('请选择原单位',''))
  if(!pick.value)return
  const original=$('unit'+pick.value)
  const allowed=original?[...original.options].map(x=>x.value):[fields.find(x=>x[0]===pick.value)[2]]
  for(const u of allowed)unit.add(new Option(u,u))
 }
 units()
 for(const el of [value,lo,hi]){el.inputMode='decimal';el.autocomplete='off'}
 value.value=r?.value||'';unit.value=r?.unit||''
 lo.value=r?.interval?.[0]??'';hi.value=r?.interval?.[1]??''
 pick.onchange=()=>{units();value.value=lo.value=hi.value=''}
 unit.onchange=()=>{lo.value=hi.value=''}
 const grid=node('div');grid.className='grid'
 for(const [label,input] of [['检验项目',pick],['原单位',unit],['原单数值',value],['参考下限',lo],['参考上限',hi]]){
  const field=node('label',label);field.append(input);grid.append(field)
 }
 const error=node('p'),save=node('button','保存并重新核对'),cancel=node('button','取消')
 error.className='warn';error.setAttribute('role','alert');save.className='primary'
 root.append(grid,node('p','仅录入清晰原单上的确切数值。区间可留空，更换单位后请重填区间。不支持限定符。'),error,save,cancel)
 function finish(){
  closeScanEditor()
  if(r)focusScan(r)
  scanChanged()
 }
 cancel.onclick=finish
 save.onclick=()=>{
  const k=pick.value,v=value.value.trim(),a=lo.value.trim(),b=hi.value.trim()
  const valid=x=>/^\d+(\.\d+)?$/.test(x)&&Number(x)<=1e7
  if(!k||!unit.value||!blankTarget(k)||(!r&&staged.some(x=>x.key===k))){error.textContent='请选择未录入的项目和原单位。';return}
  if(!valid(v)||(unit.value==='%'&&Number(v)>100)||(+v===0&&['HB0','ALB0','Cr0','Ca0','PLT0','alt'].includes(k))){error.textContent='请核对数值，不可把限定符改成等号。';return}
  if((a&&!valid(a))||(b&&!valid(b))||(a&&b&&+a>=+b)){error.textContent='请核对区间，下限必须小于上限。';return}
  const values={key:k,value:v,unit:unit.value,interval:a||b?[a||null,b||null]:null,warnings:[]}
  const row=r||{manual:true}
  Object.assign(row,values)
  if(r){r.changed=true;r.fromCsv=false;drawScanRow(r)}
  else{staged.push(row);addScanRow(row)}
  scanFilter='all';finish();focusScan(row)
  row.el.scrollIntoView({block:'center'})
 }
 root.scrollIntoView({block:'center'})
}

