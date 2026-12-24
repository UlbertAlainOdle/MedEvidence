async function loadStudy(){
 const body=$('studyBody')
 try{
  const stability=await fetch('/stability-results').then(r=>r.json()).catch(()=>({}))
  const results=await(await fetch('/domain-results')).json()
  const names={knn:'5 近邻',mahal:'收缩马氏',clip:'截断项数',margin:'接近 57% 分类阈值'}
  const fixed=x=>x.toFixed(3)
  const labels=Object.keys(results)
  body.innerHTML='<div class="tool">'+labels.map((label,i)=>'<button data-cohort="'+i+'">'+label+' · '+results[label].n+' 人</button>').join('')+'</div><div id="compare"></div>'
  function draw(label){
   for(const b of all('[data-cohort]'))b.classList.toggle('activeBtn',labels[+b.dataset.cohort]===label)
   const r=results[label]
   const interval=x=>fixed(x.value)+'<p>['+x.ci.map(fixed).join(', ')+']</p>'
   const rows=Object.keys(names).map(k=>{
    const v=r.methods[k],x=v.auc
    return '<tr><td>'+names[k]+'</td><td>'+interval(v.rho)+'</td><td>'+interval(x)+'</td><td><div class="ci"><i style="left:'+100*x.ci[0]+'%;width:'+100*(x.ci[1]-x.ci[0])+'%"></i><b style="left:'+100*x.value+'%"></b></div></td></tr>'
   }).join('')
   $('compare').innerHTML=card(label+' · '+r.errors+' / '+r.n+' 例分类错误',
    '<p>识别错误的 AUC 越高，越能将分错的病例排在前面。虚线 0.5 表示随机排序，与论文预测黏膜愈合的 AUC 不同。</p>'+
    '<div class="tablewrap"><table><thead><tr><th>排序依据</th><th>与概率误差相关性</th><th>错误识别 AUC</th><th>0　　　 0.5　　　 1</th></tr></thead><tbody>'+rows+'</tbody></table></div><p>相关性为与逐例平方误差的 Spearman 相关。方括号为 2,000 次病例重采样的 95% 区间。接近分类阈值仅作参照，不代表输入偏离。</p>')+
    card('如果只保留一部分病例','<p>按下方方法从低到高排序，优先保留低偏离病例。遇到并列全部保留，实际人数可能高于目标。仅作回放，不用于筛除真实患者。</p><select id="method" aria-label="回放排序依据">'+Object.entries(names).map(([k,n])=>'<option value="'+k+'">'+n+'</option>').join('')+'</select><div id="studyCurve"></div>')
   compare.insertAdjacentHTML('beforeend',stabilityCard(stability[label]))
   function curve(){
    const k=$('method').value
    const data=r.methods[k]
    $('studyCurve').innerHTML='<div class="tablewrap"><table><tr><th>目标覆盖</th><th>实际保留</th><th>错误数</th><th>错误率</th><th>Brier</th></tr>'+data.curve.map(c=>'<tr><td>'+c.target+'%</td><td>'+c.n+' / '+r.n+'</td><td>'+c.errors+'</td><td>'+pct(c.errors/c.n)+'</td><td>'+c.brier.toFixed(4)+'</td></tr>').join('')+'</table></div><p>错误率和 Brier 越低越好，覆盖人群也会随之改变。'+(k==='margin'?'本项优先保留远离 57% 分类阈值的病例。':'')+'</p>'
   }
   $('method').onchange=curve;curve()
  }
  for(const b of all('[data-cohort]'))b.onclick=()=>draw(labels[+b.dataset.cohort])
  draw('外部验证')
 }catch{body.textContent='汇总文件未就绪，请检查本机研究目录。'}
}
loadStudy()
function stabilityCard(r){
 if(!r)return card('IFX 重训稳定性','本机稳定性汇总未就绪。')
 const pp=x=>(100*x).toFixed(1)
 const interval=x=>x.value.toFixed(3)+' ['+x.ci.map(y=>y.toFixed(3)).join(', ')+']'
 const bands=r.bands.map((b,i)=>(i?'超过':'不超过')+' 10 个百分点的 '+b.n+' 人'+(b.flip?'，翻转比例中位数 '+pp(b.flip[1])+'%':'，人数不足 5，省略翻转比例')).join('。')
 const names={margin:'接近分类线',knn:'5 近邻偏离',mahal:'收缩马氏偏离',sd:'概率标准差',flip:'分类翻转比例'}
 const rows=Object.entries(names).map(([k,n])=>{
   const v=r.methods[k]
   return '<tr><td>'+n+'</td><td>'+v.flip.toFixed(3)+'</td><td>'+interval(v.auc)+'</td><td>'+(k==='margin'?'参照':interval(v.delta))+'</td></tr>'
 }).join('')
 return card('IFX 主模型 · 200 次重训稳定性',
 '<p>固定预处理、特征及参数，从 106 例开发样本按结局分层有放回抽样。每例统计重训后与原模型在 57% 阈值下分类相反的次数占比。</p>'+
 '<div class="grid"><div class="tile">分类翻转比例中位数<br><strong>'+pp(r.flip[1])+'%</strong></div><div class="tile">概率标准差中位数<br><strong>'+pp(r.sd[1])+'</strong> 个百分点</div></div>'+
 '<p>距分类线'+bands+'。固定样本仅更换 30 个随机种子时，概率标准差中位数为 '+pp(r.seed_sd[1])+' 个百分点。</p>'+
 '<div class="tablewrap"><table><tr><th>排序依据</th><th>与翻转比例相关性</th><th>错误识别 AUC</th><th>相对接近分类线的 AUC 差</th></tr>'+rows+'</table></div>'+
 '<p>相关性采用 Spearman 系数。方括号为 2,000 次病例重采样的 95% 区间，差值按同批病例配对计算。翻转描述重训敏感性，不能解释为原预测出错的概率。两个队列均未显示稳定的增益，保留原模型，不合成可信度分数。</p>')
}


// A presentation flag only. It never alters a probability, grade or eligibility.
const rarePosition=95
function rareDomain(d){
 return d?.available&&Math.max(d.knn,d.mahal)>=rarePosition
}
function ifxAlert(){
 const d=result.domain, rows=result.coverage||[], alerts=[]
 if(rows.length)alerts.push('请复核原值与单位　'+rows.map(t=>terms[t.id]+' '+t.value+' → '+Number(t.used.toPrecision(6))+(t.outside?'（超出开发集范围）':'（触发截断）')).join('、'))
 if(d&&!d.available)alerts.push('开发参照缺失或校验失败，无法评估多变量偏离。')
 if(rareDomain(d))alerts.push('输入组合较少见　'+[d.knn>=rarePosition?'5 近邻 P'+d.knn.toFixed(1):'',d.mahal>=rarePosition?'收缩马氏 P'+d.mahal.toFixed(1):''].filter(Boolean).join('、')+'。P95 为界面复核提示，未经临床验证，不能推算错误概率。')
 return alerts.length?'<div class="ifxalert" role="note"><b>IFX · 需要复核</b>'+alerts.map(x=>'<p>'+x+'</p>').join('')+'</div>':''
}
function ifxSections(v){
 const rows=result.coverage||[], d=result.domain
 const fold=(key,title,status,detail,open=false)=>'<details class="ifxfold" data-fold="'+key+'" '+(open?'open':'')+'><summary><b>'+title+'</b><span>'+status+'</span></summary><div class="foldbody">'+detail+'</div></details>'
 let html=''
 if(v){
  const peak=Math.abs(v.parts[0][1])||1
  const bars=v.parts.map(([name,x])=>'<div class="line"><span style="flex:1">'+clinical(name)+'</span><div class="bar"><i style="width:'+Math.abs(x/peak)*100+'%;background:'+(x>0?'#159e8e':'#d08749')+'"></i></div><b style="width:61px;text-align:right">'+(x>0?'+':'')+x.toFixed(3)+'</b></div>')
  html+='<div class="shaplead"><b>个体预测依据 · TreeSHAP</b><p>绝对贡献最大的 3 项，正值推高预测，负值降低预测。单位为对数几率。</p>'+bars.slice(0,3).join('')+'</div>'
  html+=fold('shap','其余 '+(bars.length-3)+' 项贡献','基线 '+v.base.toFixed(3),'<div class="contributions">'+bars.slice(3).join('')+'</div><p>× 表示交互特征，贡献大小不代表因果关系。</p>')
 }
 if(result.coverage){
  const table=rows.map(t=>'<div class="line"><b>'+terms[t.id]+'</b><span>'+t.value+' → '+Number(t.used.toPrecision(6))+' '+fields.find(f=>f[0]===t.id)[2]+'</span><span class="warn">'+(t.outside?'超出开发集范围':'开发集内，触发截断')+'</span></div>').join('')
  html+=fold('range','IFX 输入范围核对',rows.length?rows.filter(t=>t.outside).length+' 项超范围 · '+rows.length+' 项截断':'13 项均在范围内，未截断',table+'<p>用 106 例开发集核对 13 项连续指标。箭头表示标准单位原值到模型使用值。第 1 和 99 百分位用于截断，不能代替检验参考区间。</p>',!!rows.length)
 }
 if(d){
  const gauge=(name,value)=>'<div><div class="row"><b>'+name+'</b><b>P'+value.toFixed(1)+'</b></div><div class="track"><i style="width:'+value+'%"></i></div></div>'
  html+=fold('domain','IFX 多变量分布偏离',d.available?'近邻 P'+d.knn.toFixed(1)+' · 马氏 P'+d.mahal.toFixed(1):'无法评估',d.available?
   '<div class="grid">'+gauge('局部相似性 · 5 近邻',d.knn)+gauge('整体组合 · 收缩马氏',d.mahal)+'</div><p>与开发集 '+d.n+' 例逐一比较，越靠右表示组合越少见。'+(d.top.length?'近邻差异主要来自 '+d.top.map(k=>terms[k]||'Perianal skin tags').join('、')+'。':'')+'</p><p>使用截断前的 13 项连续指标和 Perianal skin tags。每次留出一例，比较该例与当前输入到其余参照的距离。P80 表示约八成比较中当前距离较大，平局计半。偏离位置不等于错误概率，不调整预测。</p>':'缺少可用开发参照，不能判定输入组合是否少见。',!d.available||rareDomain(d))
 }
 if(v)html+=fold('stability','模型稳定性与验证表现','仅队列研究','<p>固定预处理和特征，分层重采样重训 200 次。在外部验证中，距 57% 阈值不超过 10 个百分点的 8 人，分类翻转比例中位数为 46%，其余 52 人为 7%。内部留出组靠近阈值的仅 1 人。不能把组内波动解释为个人出错概率。详见“偏离研究”。</p>')
 return html?'<div class="ifxparts">'+html+'</div>':''
}
window.addEventListener('beforeprint',()=>{
 for(const e of all('.ifxfold:not([open])')){e.dataset.printOpened='1';e.open=true}
})
window.addEventListener('afterprint',()=>{
 for(const e of all('.ifxfold[data-print-opened]')){e.open=false;delete e.dataset.printOpened}
})
