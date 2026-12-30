import {lazy,Suspense,useEffect,useRef,useState} from "react";
import {browserCompilerEnabled,runBrowserCode,supportsBrowserLanguage,type PracticeResult} from "../../services/browserCompiler";
const RuntimeTheatre=lazy(()=>import("../bountyforge/RuntimeTheatre"));

export type TeachingCase = {label:string;code:string;illustrative_output:string;reasoning:string};
export function normalizeTeachingOutput(value:string){
 return value.replace(/\r\n/g,"\n").trim().split(/\n/).map(line=>line.trim()).join("\n");
}
/** Authored comparison plus the existing isolated BountyForge formative runner. */
export default function TeachingCaseLab({cases,language}:{cases:TeachingCase[];language?:string}){
 const [selected,setSelected]=useState(0),[prediction,setPrediction]=useState(""),[revealed,setRevealed]=useState(false),[explored,setExplored]=useState<string[]>([]);
 const current=cases[selected];
 const [draft,setDraft]=useState(cases[0]?.code??"");
 const [stdin,setStdin]=useState("");
 const [run,setRun]=useState<PracticeResult|null>(null);
 const [phase,setPhase]=useState("");
 const [runError,setRunError]=useState("");
 const active=useRef<AbortController|null>(null);
 const enabled=!!language&&browserCompilerEnabled(language);
 useEffect(()=>()=>active.current?.abort(),[]);
 const cancel=()=>{active.current?.abort();active.current=null;setPhase("");};
 const clearRun=()=>{cancel();setRun(null);setRunError("");};
 const select=(i:number)=>{clearRun();setSelected(i);setPrediction("");setRevealed(false);setDraft(cases[i]?.code??"");setStdin("");};
 const execute=async()=>{
   if(!language||!enabled||active.current||!draft.trim())return;
   const controller=new AbortController();
   active.current=controller;setRun(null);setRunError("");setPhase("connecting");
   try{
     const result=await runBrowserCode(language,draft,stdin,controller.signal,undefined,
       value=>{if(active.current===controller&&!controller.signal.aborted)setPhase(value);},
       undefined,undefined,false,true);
     if(active.current===controller&&!controller.signal.aborted)setRun(result);
   }catch(error){
     if(active.current===controller&&!controller.signal.aborted)setRunError(error instanceof Error?error.message:"The isolated compiler could not run this example.");
   }finally{
     if(active.current===controller){active.current=null;setPhase("");}
   }
 };
 if(!current)return null;
 const matches=normalizeTeachingOutput(prediction)===normalizeTeachingOutput(current.illustrative_output);
 const attempted=prediction.trim().length>0;
 const baseline=cases[0]?.code.split("\n")??[];
 const codeLines=current.code.split("\n");
 const changed=codeLines.map((line,i)=>selected!==0&&baseline[i]!==line);
 return <section aria-label="Compare runnable teaching cases" className="my-4 space-y-4 rounded-xl border border-[#d7e5dc] bg-[#ffffff] p-3 text-[#17231c] sm:p-5">
  <header><p className="font-mono text-xs text-[#146b43]">EXPLORE / PREDICT / COMPARE</p><h3 className="mt-1 text-lg font-semibold">Change the example</h3><p className="mt-2 text-xs font-medium text-emerald-800">{explored.length} / {cases.length} variants predicted correctly in this session</p><p className="mt-1 text-sm">Choose a case. Inspect the changed code, predict its output and compare with the authored explanation.</p></header>
  <div className="flex flex-wrap gap-2" role="group" aria-label="Example variants">{cases.map((item,i)=><button type="button" key={item.label} aria-pressed={selected===i} onClick={()=>select(i)} className={`min-h-11 rounded-lg border px-3 py-2 text-sm ${selected===i?"border-[#146b43] bg-[#edf6ef] font-semibold":"border-[#d7e5dc]"}`}>{explored.includes(item.label)?"✓ ":""}{item.label}</button>)}</div>
  <pre className="overflow-x-auto rounded-lg bg-[#17231c] p-3 text-xs leading-6 text-[#ffffff]"><code>{codeLines.map((line,i)=><span key={i} className={"block whitespace-pre "+(changed[i]?"bg-[#235a3d] text-white":"")}><span aria-hidden="true" className="mr-3 inline-block w-6 select-none text-right text-slate-400">{i+1}</span>{line||" "}</span>)}</code></pre>
  {selected!==0&&changed.some(Boolean)&&<p className="text-xs font-medium text-emerald-800">Highlighted lines differ from the first example. Compare what changed before predicting.</p>}<label className="block text-sm font-medium">Your predicted output<textarea value={prediction} onChange={e=>{setPrediction(e.target.value);setRevealed(false)}} rows={2} placeholder="Write the output here" spellCheck={false} className="mt-2 block w-full rounded-lg border border-[#d7e5dc] bg-white p-3 font-mono text-sm"/></label>
  <button type="button" onClick={()=>{setRevealed(true);if(attempted&&matches)setExplored(old=>old.includes(current.label)?old:[...old,current.label])}} className="min-h-11 rounded-lg border border-[#17231c] bg-[#dcefe0] px-4 py-2 text-sm font-semibold">{attempted?"Compare prediction":"Reveal teaching result"}</button>
  {revealed&&<div className="space-y-2 rounded-lg border border-[#d7e5dc] bg-[#edf6ef] p-3 motion-safe:animate-[appear_180ms_ease-out]" aria-live="polite"><p className="text-sm font-semibold">{attempted?(matches?"Correct prediction.":"Not quite. Compare your prediction with the authored output."):"Authored example output"}</p><pre className="overflow-x-auto whitespace-pre-wrap rounded bg-[#ffffff] p-2 font-mono text-sm">{current.illustrative_output}</pre>{attempted&&!matches&&<pre className="overflow-x-auto whitespace-pre-wrap rounded border bg-white p-2 font-mono text-xs">Your prediction: {prediction}</pre>}<p className="text-sm leading-relaxed">{current.reasoning}</p></div>}
  {language&&supportsBrowserLanguage(language)&&<section aria-label="Run and modify the example" className="space-y-3 border-t border-[#d7e5dc] pt-4">
    <h4 className="font-semibold text-sm">Try the real compiler</h4>
    {enabled?<><label className="block text-sm">Editable source<textarea aria-label="Editable teaching source" value={draft} onChange={e=>{clearRun();setDraft(e.target.value);}} rows={8} maxLength={120000} spellCheck={false} className="mt-2 w-full rounded-lg border border-[#d7e5dc] bg-white p-3 font-mono text-xs"/></label>
      <label className="block text-sm">Standard input (optional)<textarea aria-label="Teaching standard input" value={stdin} onChange={e=>{clearRun();setStdin(e.target.value);}} maxLength={50000} rows={2} className="mt-2 w-full rounded-lg border border-[#d7e5dc] p-3 font-mono text-xs"/></label>
      <div className="flex flex-wrap gap-2">
        <button type="button" disabled={!!phase||!draft.trim()} onClick={()=>void execute()} className="min-h-11 rounded-lg bg-[#146b43] px-4 text-sm font-semibold text-white disabled:opacity-50">Run example</button>
        {phase&&<button type="button" onClick={()=>{cancel();setRunError("Run cancelled.");}} className="min-h-11 rounded-lg border px-3 text-sm">Cancel run</button>}
        <button type="button" onClick={()=>{clearRun();setDraft(current.code);setStdin("");}} className="min-h-11 rounded-lg border px-3 text-sm">Reset source</button>
      </div>
      {phase&&<p role="status" className="text-sm">Compiler: {phase}</p>}
      {runError&&<p role="alert" className="text-sm text-red-700">{runError}</p>}
      {run&&<div className="space-y-2" role="status"><p className="font-semibold text-sm">{run.success?"Actual browser output":"Actual browser run did not succeed"}</p><pre className="whitespace-pre-wrap overflow-x-auto rounded bg-[#17231c] p-3 font-mono text-xs text-white">{run.stdout||"(no standard output)"}</pre>
      {(run.stderr||run.compile_error)&&<pre className="whitespace-pre-wrap overflow-x-auto rounded bg-red-50 p-3 text-xs text-red-800">{[run.compile_error,run.stderr].filter(Boolean).join("\n")}</pre>}
      {run.trace?.evidence==="runtime-trace"&&run.trace.events.length>0?<Suspense fallback={<p>Loading runtime events…</p>}><RuntimeTheatre trace={run.trace}/></Suspense>:<p className="text-xs">The runtime did not supply a supported event trace. Output is shown without invented events.</p>}</div>}
    </>:<p className="text-sm">The browser compiler is not configured here. You can still compare the authored example.</p>}
  </section>}
  <p className="text-xs">Authored predictions and real browser runs are separate, formative activities. Neither awards mastery or XP.</p>
 </section>;
}
