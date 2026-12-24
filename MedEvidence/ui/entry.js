// Keep the two independent selectors on the same directory and submit only the leaf code.
function regionPicker(container,id,label,directory){
 const areas=directory.find(([name])=>name==='亚洲 · 中国')[1]
 const groups=new Map(directory.filter(([,entries])=>entries!==areas))
 const root=$(container)
 root.innerHTML='<div>'+label+'</div><div class="regionPicker">'+
  ['Group','','Area'].map((suffix,i)=>'<select id="'+id+suffix+'" aria-label="'+label+' · '+['地理分区','国家或地区','中国分区'][i]+'"></select>').join('')+'</div>'
 const group=$(id+'Group'),country=$(id),area=$(id+'Area')
 const fill=(el,first,items)=>el.replaceChildren(new Option(first,''),...items.map(([key,text])=>new Option(text,key)))
 fill(group,'未知 / 暂不填写',[...groups.keys()].map(name=>[name,name]))
 fill(area,'大区不详',areas)
 function chooseCountry(){
  area.hidden=area.disabled=country.value!=='cn'
  area.value=''
 }
 function chooseGroup(){
  fill(country,'请选择国家或地区',groups.get(group.value)||[])
  country.hidden=country.disabled=!group.value
  chooseCountry()
 }
 group.oninput=chooseGroup
 country.oninput=chooseCountry
 function select(code){
  const key=areas.some(([k])=>k===code)?'cn':code
  group.value=[...groups].find(([,items])=>items.some(([k])=>k===key))?.[0]||''
  chooseGroup()
  country.value=key
  chooseCountry()
  if(key==='cn')area.value=code==='cn'?'':code
 }
 select('')
 return select
}

// Fictional laboratory values and intervals for this example only, never input defaults.
const demoLabs={
 M0:[.48,.1,.6],Lyn0:[1.6,1.1,3.2],PLT0:[265,125,350],HB0:[115,120,150],
 ESR0:[24,0,20],CRP0:[11,0,8],GGT0:[25,7,45],IBIL0:[6,2,14],DBIL0:[3,0,7],
 ALB0:[40,40,55],Ca0:[2.3,2.11,2.52],Cr0:[68,41,81],UA0:[290,155,357],ast:[27,13,35],alt:[25,7,40],
 wbc:[4.4,3.5,9.5],neu:[1.6,1.8,6.3],eos:[.68,.02,.52],bas:[.04,0,.06],
 neup:[36.36,40,75],lymp:[36.36,20,50],monp:[10.91,3,10],eosp:[15.46,.4,8],basp:[.91,0,1],
 rbc:[4.6,3.8,5.1],hct:[35.88,35,45],mcv:[78,82,100],mch:[25,27,34],mchc:[321,316,354],
 rdw:[16,11.5,14.5],rdwsd:[46,37,54],mpv:[10,7,13],pdw:[13,9,17],pltcrit:[.265,.12,.36],ret:[1.2,.5,2],
 tbil:[9,5,21],alp:[80,35,100],tp:[70,65,85],glob:[30,20,40],pa:[235,200,400],ldh:[180,120,250],
 urea:[5,2.6,7.5],cys:[.83,.55,1.1],na:[140,137,147],pot:[4.2,3.5,5.3],cl:[104,99,110],
 mg:[.85,.75,1.02],phos:[1.1,.85,1.51],co2:[24,22,29],glu:[5.8,3.9,6.1],a1c:[5.6,4,6],
 tc:[5.4,2.8,5.2],tg:[1.9,.4,1.7],hdl:[1.2,1,2.1],ldl:[3.3,1.8,3.4],apoa:[1.35,1.1,1.8],apob:[1,.6,1.1],
 fe:[7,9,30],ferr:[56,15,150],tibc:[70,45,75],tsat:[10,20,50],trf:[2.8,2,3.6],b12:[410,200,900],fol:[9,4,20],
 pt_sec:[12,10,14],inr:[1,.8,1.2],aptt:[31,25,37],fib:[4.3,2,4],tt:[17,14,21],hscrp:[11,0,3],pct:[.04,0,.05]
}
function loadFullExample(){
 const data={age:42,sex:'F',Perianal:0,altitude:34,ifx:'yes',renal:'yes',hb:'yes',liver:'yes',
  sbp:128,dbp:78,waist:88,uacr:15,ogtt:7.2,bpRx:'no',smoke:'no',dm:'no'}
 for(const [k,v] of Object.entries(data))$(k).value=v
 for(const [k,[value,lo,hi]] of Object.entries(demoLabs)){
  $(k).value=value;$('lo'+k).value=lo;$('hi'+k).value=hi
 }
 $('showrange').checked=true
 $('riskPanel').open=true
 chooseGroup('全部')
 refresh()
 // Only assumptions compatible with this synthetic scenario. Editing resets these checks.
 for(const id of ['E01','P01','P02','B01','K02','I03','D02','V01','K03','G02','W01','W02']){
  const box=$('gate'+id)
  if(!box.disabled)box.checked=true
 }
 refresh()
 $('banner').textContent='合成示例 · 42 岁女性，克罗恩病伴脂肪肝，首次 IFX 治疗前，稳定期空腹采样。71 项检验与区间均为模拟数据。已预选符合示例的联合分析，修改数据后需重新确认。'
}

function setupRangeTemplates(){
 const file=$('rangeFile'),notice=$('rangeNotice')
 const say=text=>notice.textContent=text
 const format='MedEvidence-ranges-1'
 const units=new Map(fields.map(([k,,unit])=>[k,unit]))
 const unit=k=>$('unit'+k)?.value??units.get(k)
 const hasRange=k=>present('lo'+k)||present('hi'+k)
 const limits=k=>['lo','hi'].map(side=>present(side+k)?Number($(side+k).value):null)
 const valid=pair=>Array.isArray(pair)&&pair.length===2&&pair.some(v=>v!==null)&&
  pair.every(v=>v===null||Number.isFinite(v)&&v>=0)&&(pair.includes(null)||pair[0]<pair[1])
 $('case').addEventListener('reset',()=>say(''))
 $('labs').addEventListener('input',e=>{
  if(!e.target.id.startsWith('unit'))return
  const k=e.target.id.slice(4)
  if(hasRange(k)){
   $('lo'+k).value=$('hi'+k).value=''
   say(terms[k]+' 单位已变更，旧区间已清除。请核对原值并重新匹配区间。')
  }
 })
 $('exportRanges').onclick=()=>{
  if(example)return say('合成示例的参考区间仅供演示，不能导出为本院模板。')
  const rows=[]
  for(const [k] of fields){
   if(!hasRange(k))continue
   const pair=limits(k)
   if(!valid(pair)||!$('lo'+k).validity.valid||!$('hi'+k).validity.valid)return say('请核对 '+terms[k]+' 的参考区间。')
   rows.push([k,unit(k),pair])
  }
  if(!rows.length)return say('请先按本院检验单填写参考区间。')
  if(!confirm('已核实这 '+rows.length+' 项区间适用于同一实验室、检测方法和人群？请在文件名中注明适用范围，不要包含患者信息。'))return
  const link=document.createElement('a')
  link.href=URL.createObjectURL(new Blob([JSON.stringify({format,rows},null,2)],{type:'application/json'}))
  link.download='MedEvidence-参考区间.json'
  link.click()
  setTimeout(()=>URL.revokeObjectURL(link.href),1000)
  say('已导出 '+rows.length+' 项区间，未包含患者资料和检验值。')
 }
 $('importRanges').onclick=()=>{
  if(example)return say('合成示例不使用本院模板。请清空后录入实际数据。')
  file.click()
 }
 file.onchange=async()=>{
  const source=file.files[0],version=revision
  if(!source||example)return
  file.value=''
  try{
   if(source.size>100000)throw Error()
   const data=JSON.parse(await source.text())
   if(version!==revision)return say('录入已变化，请重新导入。')
   if(data.format!==format||!Array.isArray(data.rows)||!data.rows.length||data.rows.length>units.size)throw Error()
   const seen=new Set(),matches=[],mismatch=[],kept=[]
   for(const row of data.rows){
    if(!Array.isArray(row)||row.length!==3)throw Error()
    const [k,u,pair]=row
    if(!units.has(k)||seen.has(k)||typeof u!=='string'||!valid(pair))throw Error()
    seen.add(k)
    if(!present(k))continue
    if(u!==unit(k)){mismatch.push(terms[k]);continue}
    if(hasRange(k)){kept.push(terms[k]);continue}
    matches.push(row)
   }
   const extra=(mismatch.length?' 单位不符已跳过 '+mismatch.join('、')+'。':'')+(kept.length?' 保留已有区间 '+kept.length+' 项。':'')
   if(!matches.length)return say('没有可填入的项目。请先录入检验值并核对单位。'+extra)
   if(!confirm('请确认文件「'+source.name+'」与本次检验机构、检测方法、年龄及性别相符。将填入 '+matches.length+' 项参考区间，请逐项核对。'+extra))return
   for(const [k,,[lo,hi]] of matches){
    $('lo'+k).value=lo??''
    $('hi'+k).value=hi??''
   }
   $('showrange').dispatchEvent(new Event('input',{bubbles:true}))
   chooseGroup('已填')
   say('已导入 '+matches.length+' 项参考区间，请与原单核对。'+extra)
  }catch{say('模板格式或区间无效，请使用本系统导出的 JSON 区间模板。')}
 }
}

const removedPlans=new Set()
const planned=()=>rules.filter(r=>$('plan'+r.id)?.checked)
function planModule(r){
 if(['K02','K03','K04'].includes(r.id))return 'K'
 if(['I03','H02','H03','H04'].includes(r.id))return 'H'
}
function planContext(r){
 if(r.extra.length||r.id==='L04')return ['age','sex']
 return ['G01','D02','B01','W01','W02','L03','D03','E02','N01','L05'].includes(r.id)?['age']:[]
}
function planBounds(r){
 if(['C01','L02'].includes(r.id))return r.keys.map(k=>'hi'+k)
 if(r.id==='N01')return r.keys.map(k=>'lo'+k)
 return {W01:['loneu'],H03:['hirdw'],H04:['hildh','hiIBIL0','hiret'],L05:['hiast']}[r.id]||[]
}
function jumpToField(id){
 const el=$(id)
 if(el.closest('#labs')){
  if(el.closest('.range')&&!$('showrange').checked)$('showrange').click()
  chooseGroup('专项所需')
 }
 if(el.closest('#riskPanel'))$('riskPanel').open=true
 el.scrollIntoView({block:'center'})
 if(!el.disabled)el.focus({preventScroll:true})
}
function setupPlans(){
 const unlink=()=>all('#options input').forEach(el=>delete el.dataset.linked)
 $('case').addEventListener('reset',()=>{unlink();removedPlans.clear()})
 $('addJoint').onclick=()=>{
  $('planPanel').open=true
  $('planPanel').querySelector('summary').focus({preventScroll:true})
  $('planPanel').scrollIntoView({block:'start'})
 }
 $('options').addEventListener('input',e=>delete e.target.dataset.linked)
 $('all').addEventListener('click',unlink)
 $('routine').addEventListener('click',unlink)
 $('plans').innerHTML=rules.map(r=>'<label><input type="checkbox" id="plan'+r.id+'">'+r.title+'</label>').join('')
 function select(r,active){
  if(active)removedPlans.delete(r.id)
  else removedPlans.add(r.id)
  $('plan'+r.id).checked=active
  $('confirm').checked=false
  if(!active&&r.gate)$('gate'+r.id).checked=false
  const m=planModule(r)
  if(m){
   const option=document.querySelector('#options input[value="'+m+'"]')
   if(active&&!option.checked){
    option.checked=true
    option.dataset.linked='true'
   }else if(!active&&option.dataset.linked&&!planned().some(x=>planModule(x)===m)){
    option.checked=false
    delete option.dataset.linked
   }
  }
  if(active){
   if(r.extra.length)$('riskPanel').open=true
   if(planBounds(r).length)$('showrange').checked=true
  }
  if(active||planned().length||mods().length)chooseGroup('专项所需')
  refresh()
 }
 for(const r of rules){
  $('plan'+r.id).oninput=e=>select(r,e.target.checked)
  $('include'+r.id).onclick=()=>select(r,$('include'+r.id).getAttribute('aria-pressed')!=='true')
 }
 $('selection').onclick=e=>{
  const id=e.target.dataset.remove
  if(id)select(rules.find(r=>r.id===id),false)
  if(e.target.id==='goNeeded'){
   $('planPanel').open=false
   chooseGroup('专项所需')
   if(!$('planGaps').hidden)$('planGaps').querySelector('details').open=true
   $('shown').scrollIntoView({block:'center'})
  }
 }
 $('planGaps').onclick=e=>{if(e.target.dataset.jump)jumpToField(e.target.dataset.jump)}
}
function renderPlan(selected){
 const count=selected.length
 $('planCount').textContent=count?'已选 '+count+' 项':'可选 '+rules.length+' 项'
 $('selection').hidden=$('planGaps').hidden=!count
 $('selection').innerHTML=count?selected.map(r=>'<button type="button" data-remove="'+r.id+'" aria-label="移除'+r.title+'">'+r.title+' ×</button>').join('')+'<button type="button" id="goNeeded">填写所需资料 ↓</button>':''
 if(!count){$('planGaps').innerHTML='';return}
 const missing=new Map(),alternatives=[]
 const labels={age:'年龄',sex:'性别',altitude:'居住海拔',renal:'肾功能适用条件',hb:'贫血适用条件',careRegionGroup:'肾病管理地区'}
 const add=k=>{
  if(present(k)&&!(['renal','hb'].includes(k)&&$(k).value!=='yes'))return
  missing.set(k,labels[k]||riskLabels[k]||terms[k])
 }
 const button=(id,label)=>'<button type="button" data-jump="'+id+'">'+label+'</button>'
 for(const r of selected){
  const m=planModule(r)
  if(m)need[m].forEach(add)
  planContext(r).forEach(add)
  r.extra.forEach(add)
  if(r.id==='K04'&&!present('careRegion'))missing.set('careRegionGroup',labels.careRegionGroup)
  if(r.any_input){
   if(!r.keys.some(k=>present(k)&&(r.id!=='N01'||($('showrange').checked&&+$('lo'+k).value>0)))){
    alternatives.push('<div>'+(r.id==='N01'?'任选一项并填写本地下限':'任选一项')+' '+r.keys.map(k=>button(r.id==='N01'&&present(k)?'lo'+k:k,terms[k])).join('')+'</div>')
   }
  }else{
   r.keys.forEach(add)
   for(const id of planBounds(r))if(!$('showrange').checked||!present(id))missing.set(id,terms[id.slice(2)]+(id.startsWith('hi')?' 上限':' 下限'))
  }
 }
 const details=(missing.size?'<div>'+[...missing].map(([id,text])=>button(id,text)).join('')+'</div>':'')+alternatives.join('')
 $('planGaps').hidden=!details
 const open=$('planGaps').querySelector('details')?.open
 $('planGaps').innerHTML=details?'<details'+(open?' open':'')+'><summary>待补资料 · '+(missing.size+alternatives.length)+' 项</summary>'+details+'</details>':''
}
