import {useState} from 'react';
import {experimentKind,loopIndices,joinRows,profitPercent,hasWaitCycle} from './conceptModels.mjs';
import './TopicExperiment.css';

const customers=[1,2];
const orders=[{customer:1,id:'O1'},{customer:1,id:'O2'}];
const money=(n:number)=>'₹'+n;
function Choice({labels,value,onChange}:{labels:string[];value:string;onChange:(v:string)=>void}){
 return <div className="te-controls" role="group" aria-label="Choose example">{labels.map(v=><button type="button" aria-pressed={value===v} key={v} onClick={()=>onChange(v)}>{v}</button>)}</div>
}
function Prediction({question,options,correct,explanation}:{question:string;options:string[];correct:number;explanation:string}){
 const [answer,setAnswer]=useState<number|null>(null);
 return <div className="te-prediction"><p className="te-question">{question}</p><div className="te-controls" role="group" aria-label="Predict the result">{options.map((v,i)=><button type="button" key={i} aria-pressed={answer===i} onClick={()=>setAnswer(i)}>{v}</button>)}</div>{answer!==null&&<p role="status" className="te-feedback">{answer===correct?'Correct. ':'Not quite. '}{explanation}</p>}</div>
}
function LoopLab(){
 const [bound,setBound]=useState('3'),[step,setStep]=useState(0);
 const indices=loopIndices(Number(bound)),visited=indices.slice(0,step);
 const sum=visited.reduce((a,b)=>a+b,0);
 return <><p>Imagine adding the indices of a three-element array. In this pseudocode, TO includes its ending value. An array with three elements has indices 0, 1, and 2.</p><Choice labels={['2','3']} value={bound} onChange={v=>{setBound(v);setStep(0)}}/>
 <pre>FOR i FROM 0 TO {bound}<br/>    sum ← sum + i</pre>
 <div className="te-tiles" aria-label="Array indices">{[0,1,2,3].map(n=><div key={n} data-active={visited.includes(n)} data-invalid={n===3}><strong>{n}</strong><small>{n===3?'outside array':visited.includes(n)?'visited':'valid index'}</small></div>)}</div>
 <Prediction key={bound} question="How many times does the loop body run?" options={['2','3','4']} correct={indices.length-2} explanation={'The inclusive bound '+bound+' visits '+indices.join(', ')+'.'}/>
 <div className="te-controls"><button type="button" disabled={step>=indices.length} onClick={()=>setStep(s=>s+1)}>Execute next iteration</button><button type="button" onClick={()=>setStep(0)}>Replay</button></div><p aria-live="polite" className="te-note">Visited: {visited.join(', ')||'none'} · sum = {sum}{visited.includes(3)?' · index 3 would be invalid for an array read.':''}</p></>
}
function JoinLab(){
 const [mode,setMode]=useState('LEFT JOIN');
 const [show,setShow]=useState(false);
 const rows=joinRows(customers,orders,mode==='LEFT JOIN'?'left':'inner');
 return <><p>Two customers, but both orders belong to customer 1. What happens to customer 2?</p><div className="te-tables"><table><caption>Customers</caption><thead><tr><th scope="col">ID</th></tr></thead><tbody>{customers.map(c=><tr key={c}><td>{c}</td></tr>)}</tbody></table><table><caption>Orders</caption><thead><tr><th scope="col">Order</th><th scope="col">Customer</th></tr></thead><tbody>{orders.map(o=><tr key={o.id}><td>{o.id}</td><td>{o.customer}</td></tr>)}</tbody></table></div>
 <Choice labels={['LEFT JOIN','INNER JOIN']} value={mode} onChange={v=>{setMode(v);setShow(false)}}/>
 <Prediction key={mode} question="How many output rows will there be?" options={['1','2','3']} correct={rows.length-1} explanation={mode==='LEFT JOIN'?'Two matches for customer 1 and one NULL-extended row for customer 2.':'Only the two matching pairs survive.'}/>
 <div className="te-controls"><button type="button" onClick={()=>setShow(v=>!v)}>{show?'Hide result':'Show joined rows'}</button></div>
 {show&&<table aria-label="Joined result"><thead><tr><th scope="col">Customer</th><th scope="col">Order</th></tr></thead><tbody>{rows.map(([c,o],i)=><tr key={i}><td>{c}</td><td>{o===null?'NULL':o}</td></tr>)}</tbody></table>}</>
}
function ProfitLab(){
 const [selling,setSelling]=useState('460');
 const cost=400,price=Number(selling),pct=profitPercent(cost,price),word=pct<0?'loss':pct>0?'profit':'break-even';
 return <><p>A shop invests ₹400 in an item. Compare three selling prices. Which amount should be the percentage base?</p><Choice labels={['340','400','460']} value={selling} onChange={setSelling}/>
 <div className="te-bars">{[['Cost',cost],['Selling',price]].map(([label,value])=><div key={label}><div className="te-bar-label"><span>{label}</span><strong>{money(Number(value))}</strong></div><div className="te-track"><div style={{width:(Number(value)/460*100)+'%'}}/></div></div>)}</div>
 <p className="te-note">Difference: {money(Math.abs(price-cost))} · {word}</p>
 <Prediction key={selling} question="Which percentage describes this transaction?" options={['15% loss','0%','15% profit']} correct={pct<0?0:pct>0?2:1} explanation={'(Selling − cost) ÷ cost × 100 = '+pct+'%. The original cost is always the base in this example.'}/></>
}
function DeadlockLab(){
 const [a,setA]=useState(true),[b,setB]=useState(false);
 const edges:string[][]=[];if(a)edges.push(['A','B']);if(b)edges.push(['B','A']);
 const cycle=hasWaitCycle(edges);
 return <><p>Process A holds R1; B holds R2. Each resource has one instance. Toggle requests to see whether both processes wait forever, assuming no preemption or external release.</p>
 <div className="te-controls"><button type="button" aria-pressed={a} onClick={()=>setA(x=>!x)}>A requests R2</button><button type="button" aria-pressed={b} onClick={()=>setB(x=>!x)}>B requests R1</button></div>
 <svg viewBox="0 0 320 120" className="te-graph" role="img" aria-label={'Wait-for graph: '+(edges.map(([x,y])=>x+' waits for '+y).join('; ')||'no waiting')}>
 <rect x="8" y="34" width="78" height="48" rx="9"/><rect x="234" y="34" width="78" height="48" rx="9"/><text x="47" y="55" textAnchor="middle">A</text><text x="47" y="70" textAnchor="middle">holds R1</text><text x="273" y="55" textAnchor="middle">B</text><text x="273" y="70" textAnchor="middle">holds R2</text>
 {a&&<g className="te-arrow"><path d="M88 48 H230 l-9 -5 M230 48 l-9 5"/><text x="160" y="35" textAnchor="middle">A waits for B</text></g>}
 {b&&<g className="te-arrow"><path d="M232 70 H90 l9 -5 M90 70 l9 5"/><text x="160" y="100" textAnchor="middle">B waits for A</text></g>}
 </svg>
 <Prediction key={String(a)+String(b)} question="Does this wait-for graph contain a deadlock cycle?" options={['No','Yes']} correct={cycle?1:0} explanation={cycle?'A waits for B and B waits for A. Neither can finish in this single-instance model.':'There is no cycle. Waiting alone does not establish deadlock.'}/></>
}
export default function TopicExperiment({slug,skill}:{slug:string;skill:string}){
 const kind=experimentKind(slug,skill);
 if(!kind)return null;
 const title={loop:'Where does the loop stop?',join:'Keep every customer',profit:'The percentage base',deadlock:'Who is waiting for whom?'}[kind];
 return <section className="topic-experiment" aria-label={title}><p className="te-label">GUIDED EXPERIMENT</p><h3>{title}</h3>{kind==='loop'?<LoopLab/>:kind==='join'?<JoinLab/>:kind==='profit'?<ProfitLab/>:<DeadlockLab/>}<small>Explore freely. Predictions here do not award XP, mastery or independent assessment credit.</small></section>
}
