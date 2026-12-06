import {useState,useMemo,useEffect} from "react";
import {scheduleCpu,type Process,type Policy} from "./cpuScheduling";

interface SystemLabProps {skillId?:string;onComplete?:(correct:boolean)=>void}
const INITIAL:Process[]=[{id:"P1",arrival:0,burst:5},{id:"P2",arrival:1,burst:3},{id:"P3",arrival:2,burst:6},{id:"P4",arrival:3,burst:2}];
export function SystemLab(_:SystemLabProps){
  const [processes,setProcesses]=useState(INITIAL);
  const [policy,setPolicy]=useState<Policy>("fcfs");
  const [quantum,setQuantum]=useState(2);
  const [step,setStep]=useState(0);
  const [playing,setPlaying]=useState(false);
  const result=useMemo(()=>scheduleCpu(processes,policy,quantum),[processes,policy,quantum]);
  const shown=result.slices.slice(0,step);
  const end=shown.at(-1)?.end??0;
  const final=step===result.slices.length;
  useEffect(()=>{
    if(!playing||final)return;
    const timer=window.setTimeout(()=>setStep(s=>Math.min(s+1,result.slices.length)),750);
    return()=>window.clearTimeout(timer);
  },[playing,final,step,result.slices.length]);
  useEffect(()=>{if(final)setPlaying(false)},[final]);
  function reset(){setStep(0);setPlaying(false)}
  function change(i:number,key:"arrival"|"burst",value:number){
    if(!Number.isInteger(value)||value<(key==="burst"?1:0)||value>100)return;
    setProcesses(old=>old.map((p,j)=>j===i?{...p,[key]:value}:p));reset();
  }
  return <section className="mx-auto max-w-4xl space-y-5 rounded-2xl border p-5">
    <header><h2 className="text-xl font-semibold">CPU scheduling laboratory</h2><p className="text-sm opacity-75">A CPU can run one ready process at a time. Change the policy and see how waiting time changes. This is an exploration, not an assessed attempt.</p></header>
    <div className="flex flex-wrap gap-2">{(["fcfs","sjf","rr"] as const).map(p=><button type="button" key={p} aria-pressed={p===policy} className={`rounded-lg border px-4 py-2 ${p===policy?"bg-primary/15 font-semibold":""}`} onClick={()=>{setPolicy(p);reset()}}>{p.toUpperCase()}</button>)}</div>
    <p className="text-sm">{policy==="fcfs"?"First come, first served: run the earliest arrived ready process to completion.":policy==="sjf"?"Non-preemptive shortest job first: choose the smallest burst among ready processes.":"Round robin: each ready process gets up to one quantum, then rejoins the ready queue if unfinished."}</p>
    {policy==="rr"&&<label className="flex items-center gap-3 text-sm">Time quantum <input type="range" min={1} max={10} value={quantum} onChange={e=>{setQuantum(Number(e.target.value));reset()}}/>{quantum}</label>}
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">{processes.map((p,i)=><div key={p.id} className="space-y-2 rounded-lg border p-3"><strong>{p.id}</strong><label className="block text-xs">Arrival<input type="number" min={0} max={100} value={p.arrival} className="block w-full rounded border bg-transparent p-1" onChange={e=>change(i,"arrival",Number(e.target.value))}/></label><label className="block text-xs">Burst<input type="number" min={1} max={100} value={p.burst} className="block w-full rounded border bg-transparent p-1" onChange={e=>change(i,"burst",Number(e.target.value))}/></label></div>)}</div>
    <div className="rounded-xl border p-4"><div className="mb-3 flex justify-between text-sm"><strong>CPU timeline</strong><span>t = {end}</span></div><div className="flex min-h-16 overflow-x-auto gap-1">{shown.map((s,i)=><div key={i} style={{minWidth:Math.max(44,(s.end-s.start)*26)}} className="flex flex-col items-center justify-center rounded bg-primary/10 px-2 text-sm"><strong>{s.id??"Idle"}</strong><span className="text-xs">{s.start}–{s.end}</span></div>)}{!shown.length&&<p className="text-sm opacity-60">Start or step through the schedule.</p>}</div></div>
    <div className="flex flex-wrap items-center gap-2"><button type="button" className="rounded-lg border px-3 py-2" onClick={()=>{if(final)setStep(0);setPlaying(p=>!p)}}>{playing?"Pause":"Play"}</button><button type="button" disabled={step===0} className="rounded-lg border px-3 py-2 disabled:opacity-40" onClick={()=>{setPlaying(false);setStep(s=>Math.max(0,s-1))}}>Previous</button><button type="button" disabled={final} className="rounded-lg border px-3 py-2 disabled:opacity-40" onClick={()=>{setPlaying(false);setStep(s=>Math.min(result.slices.length,s+1))}}>Next</button><button type="button" className="rounded-lg border px-3 py-2" onClick={reset}>Reset</button><span className="text-xs">{step}/{result.slices.length} segments</span></div>
    <div className="overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr>{["Process","Remaining","Completion","Waiting","Turnaround"].map(h=><th key={h} className="p-2">{h}</th>)}</tr></thead><tbody>{result.results.map(p=>{const used=shown.filter(s=>s.id===p.id).reduce((n,s)=>n+s.end-s.start,0);const done=used===p.burst;return <tr key={p.id} className="border-t"><td className="p-2">{p.id}</td><td className="p-2">{p.burst-used}</td><td className="p-2">{done?p.completion:"—"}</td><td className="p-2">{done?p.waiting:"—"}</td><td className="p-2">{done?p.turnaround:"—"}</td></tr>})}</tbody></table></div>
    {final&&<p role="status" className="rounded-lg bg-primary/10 p-3 text-sm">Average waiting time: {(result.results.reduce((n,p)=>n+p.waiting,0)/processes.length).toFixed(2)}. Compare with another policy using the same input.</p>}
  </section>;
}
export default SystemLab;
