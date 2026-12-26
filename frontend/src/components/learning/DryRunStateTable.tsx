import {useMemo,useState} from "react";
import {dryRunTable} from "../../utils/dryRunModel.mjs";
type State={caption:string;cells:{label:string;value:string}[]};
export default function DryRunStateTable({frames,index,onMove}:{frames:State[];index:number;onMove:(i:number)=>void}){
 const [open,setOpen]=useState(false);
 // Some older diagrams repeat display labels intentionally. Never merge
 // distinct cells into one table column or silently truncate a trace.
 const eligible=useMemo(()=>frames.length>=2&&frames.length<=80&&frames.every(f=>f.cells.length>=1&&f.cells.length<=12&&new Set(f.cells.map(c=>c.label)).size===f.cells.length)&&new Set(frames.flatMap(f=>f.cells.map(c=>c.label))).size<=32,[frames]);
 const table=useMemo(()=>open&&eligible?dryRunTable(frames):null,[open,eligible,frames]);
 if(!eligible)return null;
 return <section className="min-w-0 space-y-2">
  <button type="button" aria-expanded={open} className="rounded border px-3 py-2 text-sm" onClick={()=>setOpen(v=>!v)}>{open?"Hide dry-run table":"Show dry-run table"}</button>
  {table&&<div className="max-h-96 overflow-auto rounded border" tabIndex={0} role="region" aria-label="Scrollable dry-run table">
   <table className="w-full border-collapse text-left text-sm"><caption className="sr-only">Authored states. Dashes mean the value was not displayed in this state.</caption>
    <thead><tr><th scope="col" className="sticky top-0 bg-white border p-2 text-slate-900">Step</th>{table.columns.map(c=><th key={c} scope="col" className="sticky top-0 bg-white border p-2 text-slate-900">{c}</th>)}</tr></thead>
    <tbody>{table.rows.map(r=><tr key={r.index} className={r.index===index?"bg-emerald-50 text-slate-900":""}><th scope="row" className="border p-2"><button type="button" aria-current={r.index===index?"step":undefined} onClick={()=>onMove(r.index)} className="underline" title={r.caption}>{r.index+1}</button></th>{r.values.map((v,i)=><td key={i} className="border p-2 whitespace-pre-wrap">{v??"—"}</td>)}</tr>)}</tbody>
   </table>
  </div>}
 </section>;
}
