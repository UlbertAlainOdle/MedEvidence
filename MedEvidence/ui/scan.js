let scanId=0, staged=[]
function clearScan(remove=true){
 scanId++
 resetScanCsv()
 closeScanEditor();activeScan=null;scanFilter="all"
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
 h.style.left=(row.left||0)*100+'%'
 h.style.right=(1-(row.right||1))*100+'%'
 $('viewport').scrollLeft=(row.left||0)*$('sheet').clientWidth
 const slope=scanCsvSlope
 const offset=slope*((row.left||0)-.5)*$('sheet').clientWidth
 h.style.transformOrigin='top left'
 h.style.transform='skewY('+Math.atan(slope)+'rad)'
 h.style.top='calc('+row.top*100+'% + '+offset+'px)'
 h.style.height=(row.bottom-row.top)*100+'%'
 $('viewport').scrollTop=Math.max(0,row.top*$('sheet').clientHeight+offset-100)
}
function canWrite(row){
 return !row.warnings.length&&row.value&&$(row.key).value===''&&!$('lo'+row.key).value&&!$('hi'+row.key).value
}
$('sameCase').onchange=()=>reviewSelection()
function displayRows(data){
 staged=data.rows
 prepareScanCsv(data)
 $('scanStatus').textContent=data.issue||('第 '+data.page+' / '+data.pages+' 页 · 匹配 '+staged.length+' 行，'+staged.filter(r=>r.warnings.length).length+' 行需手动复查。漏项请对照原单补录。')
 $('reviewPanel').hidden=false
 $('original').src='data:image/jpeg;base64,'+data.preview
 $('scanAdd').hidden=!!data.issue&&!staged.length
 for(const r of staged)addScanRow(r)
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
 if(editingScan||!$('sameCase').checked||!chosen.length)return
 if(chosen.some(r=>!canWrite(r))){$('scanHint').textContent='表单中已有同项数据或参考范围，已取消本次导入。';return}
 let applied=0
 for(const r of chosen){
  importedScans.set(r.key,{page:Number($('scanPage').value),method:r.manual?'manual':r.changed?'corrected':'ocr',via:r.fromCsv?'csv':'page',
   original:r.manual?null:r.original,value:r.value,unit:r.unit,interval:r.refCheck?.checked?r.interval:null})
  $(r.key).value=r.value
  if($('unit'+r.key))$('unit'+r.key).value=r.unit
  if(r.refCheck?.checked&&r.interval){
   $('lo'+r.key).value=r.interval[0]??'';$('hi'+r.key).value=r.interval[1]??''
   $('showrange').checked=true;applied++
  }
 }
 $('confirm').checked=false
 all('#match input').forEach(e=>e.checked=false)
 setEntryNotice((example?'合成示例 · ':'')+'本页已写入 '+chosen.length+' 项复核值和 '+applied+' 项参考区间 · 请核对漏项')
 clearScan();chooseGroup('已填');refresh();page('entry')
}
