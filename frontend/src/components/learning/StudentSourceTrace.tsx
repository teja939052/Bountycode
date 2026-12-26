import {lazy,Suspense,useState} from "react";
const CodeTracer=lazy(()=>import("./CodeTracer"));
const languages=new Set(["c","cpp","python","java"]);
/** Opt-in formative inspection only. Never receives grading or hidden input. */
export default function StudentSourceTrace({code,language,disabled=false}:{code:string;language:string;disabled?:boolean}){
 const [open,setOpen]=useState(false),[stdin,setStdin]=useState("");
 if(!languages.has(language))return null;
 return <section className="space-y-3 rounded-xl border p-3" aria-label="Visual code analysis">
  <button type="button" disabled={disabled} aria-expanded={open&&!disabled} className="rounded-lg border px-3 py-2 text-sm disabled:opacity-50" onClick={()=>setOpen(v=>!v)}>{open&&!disabled?"Close visual trace":"Open visual trace"}</button>
  {open&&!disabled&&<><p className="text-xs text-slate-600">Inspect your source on demand. Python can also observe a browser run using your own input; function-only code is not automatically invoked.</p>
   {language==="python"&&<label className="block text-sm">Custom input for observation<textarea aria-label="Custom trace input" value={stdin} onChange={e=>setStdin(e.target.value)} maxLength={12000} className="mt-1 block w-full min-h-16 rounded-lg border p-2 font-mono text-xs"/></label>}
   <Suspense fallback={<p role="status">Opening visual trace…</p>}><CodeTracer code={code} language={language} stdin={stdin}/></Suspense>
  </>}
 </section>;
}
