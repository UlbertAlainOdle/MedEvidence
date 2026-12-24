let scanId=0, staged=[]
function clearScan(remove=true){
 scanId++
 staged=[]
 $('candidates').replaceChildren()
 $('original').removeAttribute('src')
 $('reviewPanel').hidden=true
 $('sameCase').checked=false
 $('applyScan').disabled=true
 $('scanHint').textContent=''
 $('locator').hidden=true
 $('sheet').style.width='100%'
 $('readPage').disabled=false
 if(remove){$('scanFile').value='';$('scanPage').value=1}
 $('scanStatus').textContent=remove?'已移除原图与候选，已写入的值仍保留在表单。':'准备识别。'
}
$('scanOpen').onclick=()=>page('scan')
$('discard').onclick=()=>clearScan()
$('scanFile').onchange=()=>{clearScan(false);$('scanPage').value=1}
$('scanPage').oninput=()=>clearScan(false)
$('zoom').onclick=()=>{$('sheet').style.width=$('sheet').style.width==='180%'?'100%':'180%'}
function locate(row){
 const h=$('locator')
 h.hidden=false
 h.style.top=row.top*100+'%'
 h.style.height=(row.bottom-row.top)*100+'%'
 $('viewport').scrollTop=Math.max(0,row.top*$('sheet').clientHeight-100)
}
function canWrite(row){
 return !row.warnings.length&&row.value&&$(row.key).value===''&&!$('lo'+row.key).value&&!$('hi'+row.key).value
}
function reviewSelection(){
 const n=staged.filter(r=>r.check.checked).length
 $('applyScan').disabled=!n||!$('sameCase').checked
 $('scanHint').textContent='已逐项确认 '+n+' 项。导入后仍需在表单中确认，系统不会自动分析。'
}
$('sameCase').onchange=reviewSelection
function displayRows(data){
 staged=data.rows
 $('scanStatus').textContent=data.issue||('第 '+data.page+' / '+data.pages+' 页 · 匹配 '+staged.length+' 行，'+staged.filter(r=>r.warnings.length).length+' 行需手动复查。未匹配项目不会出现。')
 $('reviewPanel').hidden=false
 $('original').src='data:image/jpeg;base64,'+data.preview
 for(const r of staged){
  const div=document.createElement('div'),btn=document.createElement('button'),msg=document.createElement('span')
  const box=document.createElement('input')
  box.type='checkbox';box.id='check_'+r.key+'_'+$('candidates').childElementCount
  box.setAttribute('aria-label','确认 '+terms[r.key]);box.disabled=!canWrite(r);r.check=box
  const title=terms[r.key]
  btn.textContent=title+' ↗';btn.onclick=()=>locate(r)
  msg.textContent=r.warnings.length?r.warnings.join(' · '):box.disabled?'表单已有记录，请手动核对':r.value+' '+r.unit
  if(box.disabled)msg.className='warn'
  div.className='line'
  box.onchange=()=>{locate(r);$('sameCase').checked=false;reviewSelection()}
  div.append(btn,msg,box)
  $('candidates').append(div)
 }
 reviewSelection()
}
$('readPage').onclick=async()=>{
 const file=$('scanFile').files[0],pg=Number($('scanPage').value)
 clearScan(false)
 if(!file||file.size>12*1024*1024||!Number.isInteger(pg)||pg<1||!fields||!rules){
  $('scanStatus').textContent='请检查文件、大小与页码，等待表单加载完成。';return
 }
 const id=scanId
 $('readPage').disabled=true
 $('scanStatus').textContent='正在本机识别，请稍候…'
 try{
  const res=await fetch('/scan?page='+pg,{method:'POST',body:file,headers:{'Content-Type':'application/octet-stream'}})
  const data=await res.json()
  if(id!==scanId)return
  if(data.error){$('scanStatus').textContent=data.error;return}
  displayRows(data)
 }catch{if(id===scanId)$('scanStatus').textContent='未完成本机识别。请检查文件或改用手动录入。'}
 finally{if(id===scanId)$('readPage').disabled=false}
}
$('applyScan').onclick=()=>{
 const chosen=staged.filter(r=>r.check.checked)
 if(!$('sameCase').checked||!chosen.length)return
 if(chosen.some(r=>!canWrite(r))){$('scanHint').textContent='表单中已有同项数据或参考范围，已取消本次导入。';return}
 for(const r of chosen){
  $(r.key).value=r.value
  if($('unit'+r.key))$('unit'+r.key).value=r.unit
 }
 $('confirm').checked=false
 all('#match input').forEach(e=>e.checked=false)
 $('banner').textContent=(example?'合成示例 · ':'')+'本页已写入 '+chosen.length+' 项复核值 · 请检查是否存在漏项，参考范围需手填'
 clearScan();chooseGroup('已填');refresh();page('entry')
}
