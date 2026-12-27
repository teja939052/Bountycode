import {useState} from "react";
import {reviewedRun} from "../../utils/dryRunModel.mjs";
import DryRunReplay from "./DryRunReplay";

/** Shared optional lesson replay; source comes only from an approved teaching
 * package and the replay is explicitly illustrative, not a live compiler trace. */
export default function AuthoredLessonTrace({source,raw}:{source:string;raw:unknown}){
 const [open,setOpen]=useState(false);
 const run=reviewedRun(raw);
 if(!run||run.scenarios.some(s=>s.frames.some(f=>!f.sourceLine||f.sourceLine>source.split("\n").length)))return null;
 return <section className="my-3 min-w-0" data-comparator-slot="reserved">
  <button type="button" className="rounded-lg border border-emerald-700 px-3 py-2 text-sm font-semibold text-emerald-900" onClick={()=>setOpen(v=>!v)} aria-expanded={open}>{open?"Hide interactive dry run":"Open interactive dry run"}</button>
  {open&&<div className="mt-3"><DryRunReplay run={run} source={source}/></div>}
 </section>;
}
