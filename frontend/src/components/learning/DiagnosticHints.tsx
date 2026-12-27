import {useState} from "react";
import {diagnosticHints,revealHints} from "../../utils/learningTimeline.mjs";
export default function DiagnosticHints({kind,scope=""}:{kind:string;scope?:string}){
 return <HintSequence key={JSON.stringify([kind,scope])} kind={kind}/>;
}
function HintSequence({kind}:{kind:string}){
 const [count,setCount]=useState(0),hints=diagnosticHints(kind);
 if(!hints.length)return null;
 return <div className="mt-2 rounded border p-2 text-xs" aria-label="Suggested debugging steps">
  <button type="button" disabled={count>=hints.length} onClick={()=>setCount(c=>Math.min(c+1,hints.length))} className="min-h-9 underline disabled:opacity-50">{count>=hints.length?"All debugging suggestions shown":"Reveal debugging suggestion "+(count+1)}</button>
  {count>0&&<ol className="list-decimal space-y-1 pl-5">{revealHints(hints,count).map((h,i)=><li key={i}>{h}</li>)}</ol>}
  <p className="mt-1 opacity-70">General next steps, not a verified diagnosis.</p>
 </div>;
}
