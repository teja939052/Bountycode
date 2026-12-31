import {useEffect,useRef,useState} from "react";
import {browserCompilerEnabled,isStandaloneProgram,runBrowserCode,type PracticeResult} from "../../services/browserCompiler";

export type TeachingCase = {label:string;code:string;illustrative_output:string;reasoning:string};
export function normalizeTeachingOutput(value:string){
 return value.replace(/\r\n/g,"\n").trim().split(/\n/).map(line=>line.trim()).join("\n");
}
/** A bounded authored experiment, not an arbitrary code execution service. */
type Props={cases:TeachingCase[];language?:string};
export default function TeachingCaseLab({cases,language}:Props){
 // A new authored sequence must not inherit the previous sequence's prediction,
 // answer exposure, or in-flight compiler request.
 return <TeachingCaseSession key={JSON.stringify([language,cases])} cases={cases} language={language}/>;
}
function TeachingCaseSession({cases,language}:Props){
 const [selected,setSelected]=useState(0),[prediction,setPrediction]=useState(""),[revealed,setRevealed]=useState(false),[explored,setExplored]=useState<number[]>([]);
 const exposed=useRef(new Set<number>());
 const [previouslyExposed,setPreviouslyExposed]=useState(false);
 const [observed,setObserved]=useState<PracticeResult|null>(null),[runError,setRunError]=useState(""),[running,setRunning]=useState(false);
 const activeRun=useRef<AbortController|null>(null);
 useEffect(()=>()=>{activeRun.current?.abort();activeRun.current=null},[]);
 const cancelRun=()=>{activeRun.current?.abort();activeRun.current=null;setRunning(false);setObserved(null);setRunError("")};
 const current=cases[selected];
 if(!current)return null;
 const select=(i:number)=>{cancelRun();setSelected(i);setPrediction("");setRevealed(false);setPreviouslyExposed(false)};
 const matches=normalizeTeachingOutput(prediction)===normalizeTeachingOutput(current.illustrative_output);
 const attempted=prediction.trim().length>0;
 const baseline=cases[0]?.code.split("\n")??[];
 const codeLines=current.code.split("\n");
 const changed=codeLines.map((line,i)=>selected!==0&&baseline[i]!==line);
 const compare=()=>{
  const alreadySeen=exposed.current.has(selected);
  setPreviouslyExposed(alreadySeen);exposed.current.add(selected);setRevealed(true);
  if(!alreadySeen&&attempted&&matches)setExplored(old=>old.includes(selected)?old:[...old,selected]);
 };
 const canRun=Boolean(language&&browserCompilerEnabled(language)&&isStandaloneProgram(language,current.code));
 const execute=async()=>{
  if(!canRun||!language||activeRun.current)return;
  const controller=new AbortController();activeRun.current=controller;
  setRunning(true);setObserved(null);setRunError("");
  try{const result=await runBrowserCode(language,current.code,"",controller.signal);
   if(activeRun.current===controller&&!controller.signal.aborted){exposed.current.add(selected);setObserved(result)};
  }catch(error){if(activeRun.current===controller&&!controller.signal.aborted)setRunError(error instanceof Error?error.message:"Practice compiler unavailable.");}
  finally{if(activeRun.current===controller){activeRun.current=null;setRunning(false);}}
 };
 return <section aria-label="Compare runnable teaching cases" className="my-4 space-y-4 rounded-xl border border-[#d7e5dc] bg-[#ffffff] p-3 text-[#17231c] sm:p-5">
  <header><p className="font-mono text-xs text-[#146b43]">EXPLORE / PREDICT / COMPARE</p><h3 className="mt-1 text-lg font-semibold">Change the example</h3><p className="mt-2 text-xs font-medium text-emerald-800">{explored.length} / {cases.length} variants predicted correctly in this session</p><p className="mt-1 text-sm">Choose a case. Inspect the changed code, predict its output and compare with the authored explanation.</p></header>
  <div className="flex flex-wrap gap-2" role="group" aria-label="Example variants">{cases.map((item,i)=><button type="button" key={item.label} aria-pressed={selected===i} onClick={()=>select(i)} className={`min-h-11 rounded-lg border px-3 py-2 text-sm ${selected===i?"border-[#146b43] bg-[#edf6ef] font-semibold":"border-[#d7e5dc]"}`}>{explored.includes(i)?"✓ ":""}{item.label}</button>)}</div>
  <pre className="overflow-x-auto rounded-lg bg-[#17231c] p-3 text-xs leading-6 text-[#ffffff]"><code>{codeLines.map((line,i)=><span key={i} className={"block whitespace-pre "+(changed[i]?"bg-[#235a3d] text-white":"")}><span aria-hidden="true" className="mr-3 inline-block w-6 select-none text-right text-slate-400">{i+1}</span>{line||" "}</span>)}</code></pre>
  {selected!==0&&changed.some(Boolean)&&<p className="text-xs font-medium text-emerald-800">Highlighted lines differ from the first example. Compare what changed before predicting.</p>}<label className="block text-sm font-medium">Your predicted output<textarea value={prediction} onChange={e=>{setPrediction(e.target.value);setRevealed(false)}} rows={2} placeholder="Write the output here" spellCheck={false} className="mt-2 block w-full rounded-lg border border-[#d7e5dc] bg-white p-3 font-mono text-sm"/></label>
  <button type="button" onClick={compare} className="min-h-11 rounded-lg border border-[#17231c] bg-[#dcefe0] px-4 py-2 text-sm font-semibold">{attempted?"Compare prediction":"Reveal teaching result"}</button>
  {revealed&&<div className="space-y-2 rounded-lg border border-[#d7e5dc] bg-[#edf6ef] p-3 motion-safe:animate-[appear_180ms_ease-out]" aria-live="polite"><p className="text-sm font-semibold">{attempted?(matches?(previouslyExposed?"Matches the authored output. This example was already revealed; comparison is practice only.":"Correct prediction."):"Not quite. Compare your prediction with the authored output."):"Authored example output"}</p><pre className="overflow-x-auto whitespace-pre-wrap rounded bg-[#ffffff] p-2 font-mono text-sm">{current.illustrative_output}</pre>{attempted&&!matches&&<pre className="overflow-x-auto whitespace-pre-wrap rounded border bg-white p-2 font-mono text-xs">Your prediction: {prediction}</pre>}<p className="text-sm leading-relaxed">{current.reasoning}</p></div>}
  {canRun&&<div className="space-y-3 rounded-lg border border-[var(--bc-border)] p-3">
   <p className="text-xs">Predict before running if you want to check your first prediction. Running first is assisted exploration.</p>
   <div className="flex flex-wrap gap-2"><button type="button" disabled={running} onClick={()=>void execute()} className="min-h-11 rounded-lg border border-[var(--bc-border)] bg-[var(--bc-brand-soft)] px-4 py-2 text-sm font-semibold">{running?"Running example…":"Run actual example"}</button>{running&&<button type="button" onClick={cancelRun} className="min-h-11 px-3 text-sm">Cancel run</button>}</div>
   {runError&&<p role="alert" className="text-sm text-rose-700">{runError}</p>}
   {observed&&<div role="status" className="space-y-2"><p className="text-sm font-semibold">Observed compiler result</p><pre className="overflow-x-auto whitespace-pre-wrap rounded bg-[#17231c] p-3 text-xs text-white">{observed.stdout||"(no stdout)"}</pre>{(observed.stderr||observed.compile_error)&&<pre className="whitespace-pre-wrap text-xs text-rose-800">{observed.compile_error||observed.stderr}</pre>}<p className="text-sm">{!observed.success?"Execution failed.":observed.output_truncated?"Output truncated; comparison unavailable.":normalizeTeachingOutput(observed.stdout)===normalizeTeachingOutput(current.illustrative_output)?"Observed output matches the authored example.":"Observed output differs from the authored example."}</p></div>}
  </div>}
  <p className="text-xs">{canRun?"The isolated browser compiler provides practice observations, not verified assessments.":"These are authored examples, not a live compiler."} Prediction and comparison are formative only and do not award mastery or XP.</p>
 </section>;
}
