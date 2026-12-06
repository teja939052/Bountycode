import React,{useState} from 'react';
import './practice.css';
// Host supplies an authenticated encounter-bound transport; no answer keys in browser.
export default function PracticePanel({item,transport}){
 return <Exercise key={item.id} item={item} transport={transport}/>;
}
function Exercise({item,transport}){
 const [answer,setAnswer]=useState(''),[hints,setHints]=useState([]),[result,setResult]=useState(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
 async function perform(action){if(busy||result)return;setBusy(true);setError('');try{if(action==='hint'){const r=await transport.hint(item.id);setHints(r.hints);}else{setResult(await transport.submit(item.id,answer));}}catch{setError('Request failed. Please retry.');}finally{setBusy(false);}}
 return <section className="bc-l-practice"><small>{item.topic} / Independent practice</small><h2>{item.prompt}</h2><form onSubmit={e=>{e.preventDefault();perform('submit');}}><label htmlFor="bc-l-answer">Your answer</label><input id="bc-l-answer" value={answer} onChange={e=>setAnswer(e.target.value)} disabled={busy||!!result} required maxLength={300}/><div className="bc-l-actions"><button disabled={busy||!!result||!answer.trim()}>Check answer</button><button type="button" disabled={busy||!!result||hints.length>=2} onClick={()=>perform('hint')}>Hint ({hints.length}/2)</button></div></form><div aria-live="polite">{hints.map((h,i)=><p key={i}>{h}</p>)}{result&&<p>{result.correct?'Correct.':'Not quite.'} {result.explanation}</p>}{error&&<p role="alert">{error}</p>}</div></section>;
}
