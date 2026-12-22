import React, {useState} from 'react'
import {createRoot} from 'react-dom/client'
import './app.js'

type Report = {cases:[string,string][],results:{method:string,ranks:number[]}[]}
function Explorer({data}:{data:Report}){
  const [filter,setFilter]=useState('all')
  const rows=data.cases.map(([question,expected],i)=>{
    const ranks=data.results.map(r=>r.ranks[i])
    if(filter==='miss'&&!ranks.includes(0)||filter==='diff'&&new Set(ranks).size===1)return null
    return <div key={question} className="card">
      <strong>{question}</strong><div className="text-sm opacity-75">Expected · {expected}</div>
      <div className="mt-3 flex flex-wrap gap-2">{data.results.map(r=>
        <span className={r.ranks[i]?'badge':'rounded-full bg-orange-100 px-3 py-1 text-xs text-orange-900'} key={r.method}>
        {r.method} · {r.ranks[i]||'miss'}</span>)}</div>
    </div>
  })
  return <div className="mt-6">
    <div className="flex flex-wrap items-center justify-between gap-3">
      <strong>Question breakdown</strong>
      <select aria-label="Filter questions" value={filter} onChange={e=>setFilter(e.target.value)}>
        <option value="all">All ranks</option><option value="miss">Any miss</option>
        <option value="diff">Methods disagree</option>
      </select>
    </div>
    {rows.some(Boolean)?rows:<p>No questions match this filter.</p>}
  </div>
}
const root=createRoot(document.getElementById('explorer')!)
Object.assign(window,{renderExplorer:(data:Report)=>root.render(<Explorer data={data}/>)})
