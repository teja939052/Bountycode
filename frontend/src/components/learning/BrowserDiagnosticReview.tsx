import {useState} from "react";
import type {BrowserDiagnostic} from "../../utils/runtimeEvidence.mjs";
import DiagnosticHints from "./DiagnosticHints";
import VisualState from "./VisualState";

/** The actual reported source locations, not an inferred execution trace. */
export default function BrowserDiagnosticReview({diagnostic,code,onJump}:{diagnostic:BrowserDiagnostic;code:string;onJump?:(line:number,column:number)=>void}){
 const identity=JSON.stringify([code,diagnostic]);
 return <DiagnosticSession key={identity} diagnostic={diagnostic} code={code} onJump={onJump}/>;
}
function DiagnosticSession({diagnostic,code,onJump}:{diagnostic:BrowserDiagnostic;code:string;onJump?:(line:number,column:number)=>void}){
 const locations=diagnostic.locations,lines=code.split("\n");
 const initial=diagnostic.line===null?0:locations.reduce((last,l,i)=>l.line===diagnostic.line?i:last,-1);
 const [index,setIndex]=useState(Math.max(0,initial));
 const active=locations[index];
 return <section className="cresnel-review min-w-0 space-y-3" aria-label="Browser error trace">
  <header><h3 className="font-semibold">Inspect the reported failure</h3>
  <p className="text-sm">{diagnostic.reportedType??diagnostic.kind.replaceAll("_"," ")}</p></header>
  {locations.length>0?<><div className="flex flex-wrap gap-2" role="group" aria-label="Reported locations">
   {locations.map((loc,i)=><button type="button" key={i} aria-pressed={index===i}
    className="rounded border px-3 py-2 text-xs aria-pressed:bg-amber-100" onClick={()=>setIndex(i)}>Line {loc.line}{loc.column?":"+loc.column:""}</button>)}
  </div>
  {active&&<><VisualState layout="relation" label="Reported code location" cells={[{label:"Line",value:String(active.line)},{label:"Column",value:active.column===null?"Not reported":String(active.column)}]}/>
  <pre className="cr-code overflow-auto" aria-label="Source near reported location">{lines.slice(Math.max(0,active.line-3),active.line+2).map((line,i)=>{
   const n=Math.max(0,active.line-3)+i+1;
   return <span key={n} className="block whitespace-pre" aria-current={n===active.line?"step":undefined} style={n===active.line?{background:"var(--cr-line,#f5dfb4)"}:undefined}>{n}  {line||" "}</span>;
  })}</pre>{onJump&&<button type="button" onClick={()=>onJump(active.line,active.column??1)}>Inspect this line in the editor</button>}</>}</>:<p className="text-sm">The runtime did not report a location in the current source.</p>}
  <p className="text-sm">{diagnostic.hint}</p><DiagnosticHints kind={diagnostic.kind}/>
  <p className="text-xs text-slate-600">Reported runtime information and general repair guidance. Not a verified root cause or assessment result.</p>
 </section>;
}
