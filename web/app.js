const $ = id => document.getElementById(id)
const names = {bm25:'BM25',cosine:'Term cosine',original:'TF-IDF + SVD',multilingual:'Multilingual MiniLM'}
function add(parent,tag,text,cls=''){
  const node=document.createElement(tag)
  node.textContent=text
  node.className=cls
  parent.append(node)
  return node
}
async function api(path,options={}){
  const response=await fetch('/api/'+path,options)
  if(!response.ok) throw Error((await response.json().catch(()=>({}))).detail||'Request failed')
  return response.json()
}
let busy=false
async function task(message,work){
  if(busy)return
  busy=true
  $('status').textContent=message
  const controls=document.querySelectorAll('button,select,input')
  controls.forEach(c=>c.disabled=true)
  try{await work();$('status').textContent=''}
  catch(err){$('status').textContent=err.message}
  finally{controls.forEach(c=>c.disabled=false);busy=false}
}
for(const button of document.querySelectorAll('nav button')) button.onclick=()=>{
  document.querySelectorAll('section').forEach(s=>s.hidden=s.id!==button.dataset.view)
  document.querySelector('nav .on').classList.remove('on')
  button.classList.add('on')
  $('crumb').textContent=button.textContent
  $('status').textContent=''
}
document.body.classList.toggle('dark',localStorage.theme==='dark')
$('theme').onclick=()=>localStorage.theme=document.body.classList.toggle('dark')?'dark':'light'
const turns=JSON.parse(sessionStorage.vmTurns||'[]')
function drawThread(){
  $('thread').replaceChildren()
  for(const turn of turns){
    const item=add($('thread'),'details','','card')
    add(item,'summary',turn.question)
    add(item,'p',turn.answer||'Evidence only')
    for(const [i,h] of turn.hits.entries())add(item,'p','['+(i+1)+'] '+h[1]+' · p. '+h[2]+' — '+h[4])
  }
}
function forget(){
  turns.length=0
  sessionStorage.removeItem('vmTurns')
  drawThread()
  $('results').replaceChildren()
}
$('clear').onclick=forget
drawThread()
function refresh({docs,methods}){
  $('sources').replaceChildren()
  for(const [name] of docs){
    const label=add($('sources'),'label','','row')
    const check=add(label,'input','')
    check.type='checkbox';check.value=name
    add(label,'span',name)
  }
  const chosen=$('method').value
  $('method').replaceChildren()
  for(const m of methods) add($('method'),'option',names[m]).value=m
  if(methods.includes(chosen)) $('method').value=chosen
  $('extra').hidden=!methods.includes('multilingual')
  $('counts').textContent=docs.length+' files · '+docs.reduce((a,d)=>a+d[1],0)+' passages'
  $('documents').replaceChildren()
  $('results').replaceChildren()
  for(const [name,count] of docs){
    const row=add($('documents'),'div','','item')
    add(row,'b',name)
    add(row,'span',count+' passage'+(count===1?'':'s'))
    add(row,'button','Remove').onclick=()=>{
      if(confirm('Delete '+name+' from this workspace?')) task('Removing…',async()=>{refresh(await api('library?name='+encodeURIComponent(name),{method:'DELETE'}));forget()})
    }
  }
}
function upload(file){
  if(!file)return
  task('Extracting text…',async()=>{
    if(file.size>5242880) throw Error('Choose a file under 5 MiB.')
    const body=new FormData()
    body.append('file',file)
    refresh(await api('library',{method:'POST',body}))
  })
}
$('file').onchange=e=>{upload(e.target.files[0]);e.target.value=''}
$('drop').ondragover=e=>e.preventDefault()
$('drop').ondrop=e=>{e.preventDefault();upload(e.dataTransfer.files[0])}
$('ask').onsubmit=e=>{
  e.preventDefault()
  if(busy)return
  const panel=$('results')
  panel.replaceChildren()
  const question=$('q').value,method=$('method').value
  task('Searching… First model use may download weights.',async()=>{
    const sources=Array.from(document.querySelectorAll('#sources input:checked'),x=>x.value)
    if(sources.length>3)throw Error('Select up to three documents.')
    const history=turns.slice(-2).flatMap(t=>[t.question,t.answer||''])
    const body=JSON.stringify({question,method,sources,history,minimum:Number($('minimum').value),rag:$('rag').checked})
    const {hits,answer,warning,support,excluded}=await api('search',{method:'POST',headers:{'Content-Type':'application/json'},body})
    if(excluded)add(panel,'p',excluded+' passages below the overlap threshold. Lower it to include weaker matches.')
    turns.push({question,answer,hits})
    if(turns.length>10)turns.shift()
    drawThread()
    try{sessionStorage.vmTurns=JSON.stringify(turns)}catch{}
    for(const source of sources)if(!hits.some(h=>h[1]===source))add(panel,'p','No matching evidence in '+source)
    if(warning)add(panel,'p',warning)
    if(answer){
      const box=add(panel,'div','','card')
      add(box,'small','OLLAMA · VERIFY CITATIONS')
      for(const part of answer.split(/(\[\d+\])/g)){
        const i=Number(part.slice(1,-1))-1
        if(part.startsWith('[')&&hits[i])add(box,'button',part).onclick=()=>$('hit'+i).scrollIntoView({block:'center'})
        else add(box,'span',part)
      }
    }
    add(panel,'b',hits.length?names[method]+' · '+hits.length+' results for “'+question+'”':'No matching passages. Try different terms or add documents.')
    hits.forEach(([score,source,page,offset,text],i)=>{
      const card=add(panel,'div','','card')
      card.id='hit'+i;const row=add(card,'div','','row')
      add(row,'b','['+(i+1)+'] '+source)
      add(row,'span','Page '+page+' · Offset '+offset)
      add(row,'span','Score '+score,'badge')
      const info=support[i]
      const audit=add(card,'details','')
      add(audit,'summary',Math.round(info.coverage*100)+'% term overlap')
      add(audit,'p','Matched words: '+(info.matched.join(', ')||'none'))
      add(audit,'p','Missing words: '+(info.missing.join(', ')||'none'))
      add(card,'p',text)
      add(card,'button','Open passage').onclick=()=>{
        const dialog=add(document.body,'dialog','','card')
        dialog.style.maxWidth='min(90vw,760px)'
        add(dialog,'b',source+' · Page '+page)
        add(dialog,'p',text)
        add(dialog,'button','Close').onclick=()=>dialog.close()
        dialog.onclose=()=>dialog.remove()
        dialog.showModal()
      }
    })
  })
}
$('q').onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();$('ask').requestSubmit()}}
document.querySelectorAll('#examples button').forEach(b=>b.onclick=()=>{$('q').value=b.textContent;$('ask').requestSubmit()})
$('run').onclick=()=>task('Running retrieval trials…',async()=>{
  const report=await api('benchmark?dense='+$('dense').checked)
  const panel=$('charts')
  panel.replaceChildren()
  for(const r of report.results){
    const card=add(panel,'div','','card')
    add(card,'b',names[r.method]+' · '+(100*r.top1).toFixed(1)+'% top 1')
    add(add(card,'div','','track'),'div','','fill').style.width=r.top1*100+'%'
    add(card,'p','Hit@3 '+(100*r.hit3).toFixed(1)+'% · MRR@3 '+r.mrr.toFixed(3)+' · Median '+r.ms+' ms · Build '+r.build_ms+' ms')
  }
  add(panel,'button','Export JSON').onclick=()=>{
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}))
    a.download='vectormind-results.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }
  if(window.renderExplorer)window.renderExplorer(report)
  else report.cases.forEach(([q,expected],i)=>{
    const row=add(panel,'div','','item')
    add(row,'b',q+' → '+expected)
    add(row,'span',report.results.map(r=>names[r.method]+': '+(r.ranks[i]||'miss')).join(' · '))
  })
})
task('Opening workspace…',async()=>refresh(await api('library')))
