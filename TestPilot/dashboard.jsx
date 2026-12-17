import React,{useState,useEffect} from 'react'
import {createRoot} from 'react-dom/client'

async function api(url,body){
  const r=await fetch(url,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  const data=await r.json()
  if(!r.ok) throw Error(JSON.stringify(data.detail))
  return data
}
function Dashboard(){
  const [history,setHistory]=useState([]), [report,show]=useState(), [note,say]=useState('')
  async function refresh(){
    const rows=await api('/history')
    setHistory(rows);show(rows[0])
  }
  useEffect(()=>{refresh().catch(e=>say(e.message))},[])
  async function check(file){
    try{
      if(file?.size>1000000) throw Error('Choose a JSON file under 1 MB.')
      await api('/run',file?JSON.parse(await file.text()):await api('/ui/sample.json'))
      await refresh();say('')
    }catch(e){say(e.message)}
  }
  return <main>
    <header><strong>✦ TestPilot</strong><small>LOCAL FIXTURE / OPENAPI 3</small></header>
    <h1>Where does your API break?</h1>
    <p>Check the limits of GET requests. The sample runs against a simulated books API. Other paths generate a test plan.</p>
    <section><button onClick={()=>check()}>Run sample ↗</button><label>Import JSON <input type="file" accept=".json" onChange={e=>e.target.files[0]&&check(e.target.files[0])}/></label></section>
    {report&&<article><section><b>{report.cases.length} boundary checks</b><small>{['pass','fail','planned'].map(s=>report.cases.filter(c=>c.status===s).length+' '+s).join('   /   ')}</small></section>
      <table><thead><tr>{['Request','Case','Expected','Actual','Result'].map(h=><th key={h}>{h}</th>)}</tr></thead>
      <tbody>{report.cases.map((c,i)=><tr key={i}><td><code>{c.path}?{c.name}={c.value}</code></td><td>{c.label}</td><td>{c.expected}</td><td>{c.actual??'—'}</td><td className={c.status}>{c.status}</td></tr>)}</tbody></table>
      <a download="report.json" href={'data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(report,null,2))}>Export JSON ↓</a>
      {report.at===history[0]?.at&&<button onClick={()=>api('/explain',{}).then(r=>say(r.note)).catch(e=>say(e.message))}>Explain latest failure</button>}</article>}
    <p role="status">{note}</p>
    <details><summary>Recent runs ({history.length})</summary>{history.map(r=><button key={r.at} onClick={()=>{show(r);say('')}}>{new Date(r.at).toLocaleString()}</button>)}</details>
    <p><small>Explanation runs locally unless an API key is configured. With a key, failure labels and numeric results go to OpenAI.</small></p>
  </main>
}
createRoot(document.querySelector('#root')).render(<Dashboard/>)
