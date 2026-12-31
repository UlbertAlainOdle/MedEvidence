// Keep case facts in the browser. Only topic and optional result codes go to the worker.
let languageRevision=0, languageInfo=null
function clearLanguage(full=false){
 languageRevision++
 $('languageOutput').hidden=true
 $('languageAudience').hidden=true
 setPatientView(false)
 $('languageQuestions').replaceChildren()
 for(const id of ['patientOverview','patientSynthesis','clinicianChecklist'])$(id).replaceChildren()
 $('languageState').textContent=''
 if(full){
  languageInfo=null
  $('languageScope').replaceChildren()
  $('reportExtras').replaceChildren()
  $('languageCase').checked=false
  $('languageCaseLabel').hidden=true
  $('languageTopic').replaceChildren()
  for(const id of ['languageFact','languageSource','languageModel','languageRenal'])$(id).textContent=''
 }
 $('languageRun').disabled=!languageInfo
}
function languageInput(){
 const option=$('languageTopic').selectedOptions[0]
 const data={topic:option.value}
 if($('languageCase').checked&&option.dataset.branch)data.branch=option.dataset.branch
 return data
}
function showLanguageTopic(){
 clearLanguage()
 const {topic,branch}=languageInput()
 $('languageCaseLabel').hidden=!$('languageTopic').selectedOptions[0].dataset.branch
 const renal=topic==='renal'&&branch
 $('languageRenal').hidden=!renal
 $('languageRenal').textContent=renal?'本次结果解读 · '+languageInfo.branches.renal[branch]:''
 $('languageHeading').textContent=branch&&!renal?'本次结果解读 · 依据程序分级，模型可见':'模型可见的通用说明'
 $('languageSource').textContent=renal?languageInfo.renalSource:branch?languageInfo.branches[topic][branch]:languageInfo.topics[topic]
 $('languageFact').textContent=$('languageTopic').selectedOptions[0].dataset.fact
}
async function openLanguage(){
 clearLanguage(true)
 const token=languageRevision
 $('languageBack').hidden=!result
 $('languageEntry').hidden=!!result
 $('languageModel').textContent='正在检查本机运行环境…'
 try{
  const response=await fetch('/local-language')
  if(!response.ok)throw Error()
  const info=await response.json()
  if(token!==languageRevision)return
  languageInfo=info
  function add(key,title,fact,branch){
   const option=new Option(title,key)
   option.dataset.fact=fact
   if(info.branches[key]?.[branch])option.dataset.branch=branch
   $('languageTopic').add(option)
  }
  const r=result?.results||{}
  const prefix=(example?'合成示例 · ':'')+'仅在页面显示　'
  if(r.I&&!result.clips?.length)add('ifx',names.I,prefix+'52 周黏膜愈合概率估计 '+pct(r.I.prob),r.I.positive?'above':'below')
  if(r.K)add('renal',names.K,prefix+'eGFRcr '+renalValue(r.K[0])+' mL/min/1.73 m² · '+r.K[2],r.K[2])
  if(r.H)add('hb',names.H,prefix+level[r.H],r.H)
  if(r.L)add('liver',names.L,prefix+level[r.L[1]],r.L[1])
  add('labs','检验参考区间',result?prefix+'报告中有 '+result.notes.length+' 项参考区间提示。':'通用示例。完成单例评估后可选择相应专项。')
  renderMode()
 }catch{
  if(token===languageRevision)$('languageModel').textContent='无法连接本机工作台，请重新检查。'
 }
}
function reportCodes(){
 return Object.fromEntries(all('#languageScope input:checked').map(box=>[box.value,box.dataset.branch]))
}
function renderMode(){
 if(!languageInfo)return
 clearLanguage()
 const large=$('languageMode').value==='large'
 $('languageLight').hidden=large
 $('languageLarge').hidden=!large
 $('languageTitle').textContent=(example?'合成示例 · ':'')+(large?'患者解读草稿 · 供医生审阅':'就诊问题 · 供医生审阅')
 const info=languageInfo
 const reason=large?info.largeReason:info.reason
 $('languageModel').textContent=(large?'患者解读':info.model)+' · '+(reason||(info.cuda?'优先尝试 GPU':'CPU 模式'))
 $('languageRun').textContent=reason?'预览离线模板':large?'生成患者解读':'生成沟通问题'
 if(!large)return showLanguageTopic()
 const scope=$('languageScope')
 scope.replaceChildren()
 for(const o of $('languageTopic').options){
  if(!o.dataset.branch)continue
  const label=document.createElement('label'),box=document.createElement('input')
  box.type='checkbox';box.checked=true;box.value=o.value;box.dataset.branch=o.dataset.branch
  box.onchange=scopeChanged
  label.append(box,o.textContent+'　'+info.branches[o.value][o.dataset.branch])
  scope.append(label)
 }
 renderExtras()
 $('languageEmpty').hidden=!!result
 scopeChanged()
}
$('languageMode').onchange=renderMode
$('languageCheck').onclick=openLanguage
$('languageTopic').onchange=()=>{
 $('languageCase').checked=false
 showLanguageTopic()
}
$('languageCase').onchange=showLanguageTopic
$('languageClear').onclick=()=>clearLanguage()
$('languageRun').onclick=async()=>{
 clearLanguage()
 const token=languageRevision
 $('languageRun').disabled=true
 const large=$('languageMode').value==='large'
 const input=large?{report:reportCodes()}:languageInput()
 $('languageState').textContent='正在准备草稿…'
 try{
  const onlyRules=large&&!Object.keys(input.report).length
  const response=onlyRules?null:await fetch('/local-language',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify(input)})
  if(response&&!response.ok)throw Error()
  const draft=onlyRules?{mode:'template',reason:'仅整理已有分析结果'}:await response.json()
  if(token!==languageRevision)return
  if(large){
   renderPatientDraft(input.report,draft)
   $('languageAudience').hidden=false
  }else{
   const {topic,branch}=input
   if(branch&&draft.summary!==languageInfo.branches[topic][branch])throw Error()
   $('languageQuestions').replaceChildren(...draft.questions.map(q=>{
    const item=document.createElement('li')
    item.textContent=q
    return item
   }))
  }
  $('languageState').textContent=draft.mode==='local'?(large?'用途说明和就诊问题由本机生成 · ':draft.summary?'首问引用分级，追问由本机生成 · ':'本机生成 · ')+draft.device+' · '+draft.seconds+' 秒':'离线模板 · '+draft.reason
  $('languageOutput').hidden=false
 }catch{
  if(token===languageRevision){
   clearLanguage()
   $('languageState').textContent='未能完成草稿，请核对评估结果后重试。'
  }
 }finally{
  if(token===languageRevision)$('languageRun').disabled=false
 }
}
