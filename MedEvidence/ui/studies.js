// Report presentation only. Never derive a probability or change a clinical decision here.
const paperGrade={I:'B',K:'A',H:'A',L:'B'}
const pureFormula=new Set(['E01','P01','P02','T01','D01','E02'])
const forecast=new Set(['I','V01','K04','L04'])
const codes={I:'IFX',K:'K01',H:'H01',L:'L01'}
const paperName=k=>names[k]||rules.find(r=>r.id===k).title
function statusFor(k){
 const d=snapshot.data, rule=rules.find(x=>x.id===k)
 const selected=rule?(!rule.gate||snapshot.checked.includes(k)):snapshot.modules.includes(k)
 const state=(name,why)=>({name,why})
 if(k in result.results||result.combined.some(x=>x.id===k))return state('已出结果','')
 if(!rule&&!selected)return state('未选择','本次未勾选此专项。')
 if(!rule){
  const msg=result.blocked[k]||''
  if(/矛盾|核对|不一致/.test(msg))return state('待复核',msg)
  const age={I:[11,59],H:[15,65],K:[18,120],L:[35,65]}[k]
  if(d.age&&(d.age<age[0]||d.age>age[1]))return state('不适用','本版适用年龄为 '+age.join('–')+' 岁。')
  if(k==='H'&&d.altitude>=500)return state('不适用','该分级仅支持海拔低于 500 m 的未调整 Hb。')
  if(d[flags[k]]==='no')return state('不适用','已确认不符合本版条件。')
  const missing=need[k].filter(x=>!(x in d)&&x!==flags[k])
  if(missing.length)return state('缺资料','待补 '+missing.map(x=>terms[x]||({age:'年龄',sex:'性别',altitude:'海拔',Perianal:'Perianal skin tags'})[x]).join('、'))
  return state('待确认',d[flags[k]]?msg:'尚未确认研究适用条件。')
 }
 const bad=rule.keys.filter(x=>result.review_fields.includes(x))
 if(bad.length)return state('待复核','原单数据有冲突，请核对 '+bad.map(x=>terms[x]).join('、')+'。')
 if(k==='K04'&&result.results.K?.[0]>=60)return state('不适用','本次 eGFRcr ≥60，超出 KFRE 的 G3–G5 范围。')
 if(k==='V01'&&d.age&&(d.age<30||d.age>74))return state('不适用','Framingham 限 30–74 岁。')
 if(['K02','K03','K04','G01','G02','L03','L04','L05','I03','D02','D03','H02','H03','H04','B01','W01','W02','N01','E02'].includes(k)&&d.age&&d.age<18)return state('不适用','本版仅限成人。')
 if(k==='G01'&&d.dm&&d.dm!=='no')return state('不适用','已确诊糖尿病，不使用该初筛路径。')
 if(['H02','H03','H04','I03'].includes(k)&&result.results.H==='not_below_cutoff')return state('不适用','Hb 未达到本版贫血分级条件。')
 const hint=snapshot.hints[k]
 if(/冲突|已选 CKD|已确诊|需稳定期/.test(hint))return state('不适用',hint)
 if(hint&&!['确认后评估','自动核对'].includes(hint))return state(/复核/.test(hint)?'待复核':'缺资料',hint)
 if(!selected)return state('待确认','尚未勾选该研究的适用条件。')
 if(['K02','K03','K04'].includes(k)&&!result.results.K)return state('待复核','肾功能专项尚无有效结果。')
 if(['H02','H03','H04','I03'].includes(k)&&!result.results.H)return state('待复核','贫血专项尚无有效结果。')
 if(k==='G01'&&result.results.H&&result.results.H!=='not_below_cutoff')return state('待复核','本次有贫血提示，需核实 HbA1c 干扰。')
 if(['V01','L04','K04','L05','K02','L03','P01','P02','G02','D01','D02','E01','E02','T01','B01'].includes(k))return state('待复核','请核对输入值、单位及公式的适用范围。')
 return state('未触发','未满足本规则的提示条件，不能据此排除异常。')
}
function studyPanel(k,body,appendix='',compact=false){
 const rule=rules.find(x=>x.id===k), pop=result.population.items[k]
 const {name,why}=statusFor(k), ok=name==='已出结果'
 const grade=rule?rule.grade:paperGrade[k]
 const [src,desc]=(rule?rule.source:sources[k]).split('｜')
 const gate=rule?(rule.gate?'须符合以下条件，'+rule.gate:'依据同次检验结果自动核对。'):labels[k]
 const inputs=rule?[rule.keys.map(x=>terms[x]).join(rule.any_input?' 或 ':' + '),...rule.extra.map(x=>riskLabels[x].split(' · ')[0])]:[]
 if(['K03','K04','V01','G02','L04'].includes(k))inputs.unshift('Age','Sex')
 const basis=rule?inputs.join(' + '):desc.replace(/^候选 [AB]。/,'')

 const applicable=name==='不适用'
 const region=pop?regionLabel(pop):applicable?'本次不适用':pureFormula.has(k)?'不适用 · 算术公式':forecast.has(k)?'未单独评估':'不按地区分级'
 const fit=pop?.reason||(applicable?'本次未满足使用条件，不进行地区匹配。':
  pureFormula.has(k)?'按同批检验值计算，地区匹配不适用。':
  !ok?'本次未出具结果，暂未评价地区适用性。':
  forecast.has(k)?'本版未单独评价目标人群的地区适配性。':
  '本项按所列条件核对，未设置地区分级。')
 const domain=result.domain
 const shift=applicable?'本次不适用':k==='I'&&domain?.available?'近邻 P'+domain.knn.toFixed(1)+' · 马氏 P'+domain.mahal.toFixed(1):forecast.has(k)?'未评估':'不适用 · 公式或规则'
 const stability=applicable?'本次不适用':k==='I'?'仅队列研究':forecast.has(k)?'未评估':'不适用 · 固定计算'
 const field=(label,value,cls='')=>'<div><span>'+label+'</span><b class="'+cls+'">'+value+'</b></div>'
 const evidence=grade?'候选 '+grade:'U · 待评级'
 const label=(k in names&&!ok?'暂停 · ':'')+name
 const header='<div class="card studyunit" data-study="'+k+'"><div class="studyhead"><h2><small>'+(codes[k]||k)+'</small>'+paperName(k)+'</h2><span class="pill '+(ok?'':applicable?'checkStop':'checkWarn')+'">'+label+'</span></div>'
 return (compact?'<div class="studyunit">':header)+
  (k==='I'?ifxAlert():'')+
  '<div class="finding">'+(ok?body:'<b>'+why+'</b>')+'</div>'+
  '<div class="studyfacts">'+field('研究证据',evidence,grade?'grade'+grade:'')+field(k==='K04'?'校准版本':'地区对照',region,pop?'pop'+pop.level:'')+field('分布偏离',shift)+field('预测稳定性',stability)+'</div>'+
  '<div class="studytext">'+'<p><b>适配说明</b>'+fit+'</p>'+
  '<p><b>适用条件</b>'+gate+'</p><p><b>研究依据</b>'+(k==='I'?src+' · '+ifxLinks()+' · 项目内部证据评级待复核':(rule?refLink(rule.url,src):src)+' · 研究待审')+'</p>'+
  '<p><b>'+(rule?'相关输入':'研究说明')+'</b>'+basis+'</p></div>'+appendix+'</div>'
}
function notRun(){
 const rest=[...Object.keys(names),...rules.map(r=>r.id)].filter(k=>!(k in result.results)&&!(k in result.blocked)&&!result.combined.some(x=>x.id===k)&&!result.pending.includes(k))
 const related=[],other=[]
 for(const k of rest){
  if(snapshot.excluded?.includes(k))continue
  const r=rules.find(x=>x.id===k)
  const touched=r&&r.keys.some(x=>x in snapshot.data)
  const {name,why}=statusFor(k)
  const row='<details class="rowdetail"><summary class="checkrow"><b>'+paperName(k)+'</b><span>'+name+'</span><span>'+why+'</span></summary>'+studyPanel(k,'','',true)+'</details>'
  ;(touched?related:other).push(row)
 }
 const group=(title,rows,open)=>rows.length?'<details class="card checks '+(open?'related':'unused')+'" '+(open?'open':'')+'><summary>'+title+' · '+rows.length+' 项</summary><h3>'+title+'</h3>'+rows.join('')+'</details>':''
 return group('相关研究 · 本次未出结果',related,true)+group('其他研究 · 未选择或缺少输入',other,false)
}
