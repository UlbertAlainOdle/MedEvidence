// Display preferences only. Never use case data in the diagnostic requests.
const glyphs={
 home:'M3 10L12 3L21 10V21H15V14H9V21H3Z',
 batch:'M3 4H21V20H3ZM3 10H21M3 15H21M10 4V20',
 history:'M3 11A9 9 0 1 1 5 18M3 5V11H9M12 7V12L16 15',
 entry:'M12 4V20M4 12H20',
 scan:'M3 9V4H8M16 4H21V9M21 15V20H16M8 20H3V15M3 12H21M8 8H16M8 16H14',
 analysis:'M3 3V21H21M8 16V11M13 16V6M18 16V9',
 report:'M5 3H15L20 8V21H5ZM14 3V9H20M9 13H16M9 17H14',
 research:'M10 3H14M11 3V10L4 20H20L13 10V3M8 15H16',
 study:'M2 18Q8 18 10 8T16 10T22 18M3 21H21',
 sources:'M12 6Q8 3 2 5V19Q8 17 12 20Q16 17 22 19V5Q16 3 12 6V20',
 assistant:'M10 4Q11 13 19 13Q11 14 10 22Q9 14 2 13Q9 12 10 4M19 2V8M16 5H22',
 openGuide:'M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10L16 15L22 21M7 10H13M10 7V13',
 openCheck:'M12 2L21 6V12Q20 18 12 22Q4 18 3 12V6ZM8 12L11 15L16 9'
}
for(const b of all('nav button,.dashCard')){
 const path=glyphs[b.dataset.page||b.dataset.open||b.id]
 b.insertAdjacentHTML('afterbegin','<svg aria-hidden="true" viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="'+path+'"/></svg>')
}
const systemTheme=matchMedia('(prefers-color-scheme: dark)')
let mode='system',dense=false
try{
 mode=({'':'light',light:'light',dark:'dark'})[localStorage.theme]||'system'
 dense=localStorage.density==='compact'
}catch{}
function appearance(){
 document.body.classList.toggle('dark',mode==='dark'||mode==='system'&&systemTheme.matches)
 document.body.classList.toggle('dense',dense)
 $('theme').textContent={light:'浅色',dark:'深色',system:'跟随系统'}[mode]
 $('theme').title='切换主题 · 跟随系统 / 深色 / 浅色'
 $('density').textContent=dense?'舒展显示':'紧凑显示'
}
$('theme').onclick=()=>{
 mode=mode==='system'?(systemTheme.matches?'light':'dark'):mode===(systemTheme.matches?'light':'dark')?(systemTheme.matches?'dark':'light'):'system'
 appearance()
 try{localStorage.theme=mode}catch{}
}
$('density').onclick=()=>{
 dense=!dense;appearance()
 try{localStorage.density=dense?'compact':'regular'}catch{}
}
systemTheme.addEventListener('change',appearance)
appearance()
$('toTop').onclick=()=>window.scrollTo(0,0)
window.addEventListener('scroll',()=>{$('toTop').hidden=scrollY<600},{passive:true})
function reportNavigation(active){
 $(active).setAttribute('aria-pressed','true')
 const heads=all('#report h2').filter(h=>!h.closest('details'))
 if(heads.length<2)return
 const select=document.createElement('select')
 select.setAttribute('aria-label','跳转到报告章节')
 select.add(new Option('跳转到章节…',''))
 heads.forEach((h,i)=>select.add(new Option(h.textContent.trim(),i)))
 select.onchange=()=>{
  const h=heads[select.value]
  if(h){h.tabIndex=-1;h.focus({preventScroll:true});h.scrollIntoView({block:'start'})}
  select.value=''
 }
 $('report').querySelector('.tool').append(select)
}
async function syntheticPrediction(){
 const data={age:42,sex:'F',Perianal:'0',ifx:'yes',homeRegion:'cn_e'},units={}
 for(const [k,,u] of fields)if(need.I.includes(k)){data[k]=demoLabs[k][0];units[k]=u}
 const res=await fetch('/evaluate',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({modules:['I'],data,units,confirmed:true,checked:[],excluded:[],ranges:{},reviewed:false}),signal:AbortSignal.timeout(30000)})
 const ans=await res.json()
 return res.ok&&Math.abs(ans.results?.I?.prob-.2547)<.001
}
async function storageProbe(){
 const key='MedEvidence.probe.'+crypto.randomUUID()
 try{localStorage.setItem(key,'test');return localStorage.getItem(key)==='test'}
 finally{localStorage.removeItem(key)}
}
const probes=[
 ['检验目录',()=>fields.length===71&&new Set(fields.map(r=>r[0])).size===71,'请刷新并核对程序版本'],
 ['CSV 读取',async()=>{
  const r=await fetch('/batch-preview?kind=csv&mode=inspect&sheet=0&header=1',{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:'HB0[g/L]\n115\n',signal:AbortSignal.timeout(8000)})
  return r.ok&&(await r.json()).rowCount===1
 },'请检查本机服务'],
 ['IFX 合成示例预测',syntheticPrediction,'请核对模型文件和本机服务'],
 ['浏览器临时读写',storageProbe,'请检查浏览器存储权限和空间'],
 ['归档加解密',async()=>{
  const iv=crypto.getRandomValues(new Uint8Array(12))
  const key=await archiveKey(crypto.randomUUID(),crypto.getRandomValues(new Uint8Array(16)))
  const opts={name:'AES-GCM',iv}
  const bytes=await crypto.subtle.encrypt(opts,key,enc.encode('test'))
  return dec.decode(await crypto.subtle.decrypt(opts,key,bytes))==='test'
 },'请使用支持 Web Crypto 的浏览器']
]
async function runChecks(){
 if($('checkAgain').disabled)return
 $('checkAgain').disabled=true
 $('checkList').replaceChildren()
 await Promise.all(probes.map(async([name,test,help])=>{
  const row=node('p',name),state=node('b','检查中')
  row.append(state);$('checkList').append(row)
  let ok=false
  try{ok=await test()}catch{}
  state.textContent=ok?'通过':'未通过 · '+help
  state.style.color=ok?'var(--teal)':'var(--warn)'
 }))
 $('checkAgain').disabled=false
}
$('openCheck').onclick=()=>{$('diagnostics').showModal();runChecks()}
$('closeCheck').onclick=()=>$('diagnostics').close()
