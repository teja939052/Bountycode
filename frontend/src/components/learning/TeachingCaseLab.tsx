import {lazy,Suspense,useEffect,useRef,useState} from "react";
import {DEFAULT_SCENE_SPEED,SCENE_SPEEDS,useScenePlayback} from "./useScenePlayback";
import {browserCompilerEnabled,isStandaloneProgram,runBrowserCode,supportsBrowserLanguage,type PracticeResult} from "../../services/browserCompiler";
import TeachingOutputComparison,{normalizeTeachingOutput} from "./TeachingOutputComparison";
export {normalizeTeachingOutput} from "./TeachingOutputComparison";

const RuntimeTheatre=lazy(()=>import("../bountyforge/RuntimeTheatre"));

export type TeachingTraceFrame = {line:number;title:string;explanation:string;state:{label:string;value:string}[];input?:{text:string;cursor:number};pairs?:{size:number;visited:string[];missing:string[];active?:string}};
export type TeachingCase = {label:string;code:string;illustrative_output:string;reasoning:string;stdin?:string;trace?:TeachingTraceFrame[];exactOutput?:boolean};
/** Java input trace cursors are UTF-16 offsets, including surrogate pairs. */
export function inputCharacters(text:string,cursor:number){
 let offset=0;
 return Array.from(text,(character,index)=>{
  const start=offset;offset+=character.length;
  return {character,index,offset:start,consumed:offset<=cursor,current:start<=cursor&&cursor<offset};
 });
}
/** A bounded authored experiment, not an arbitrary code execution service. */
type Props={cases:TeachingCase[];language?:string;title?:string};
export default function TeachingCaseLab({cases,language,title}:Props){
 // A new authored sequence must not inherit the previous sequence's prediction,
 // answer exposure, or in-flight compiler request.
 return <TeachingCaseSession key={JSON.stringify([language,cases])} cases={cases} language={language} title={title}/>;
}
function TeachingCaseSession({cases,language,title}:Props){
 const [selected,setSelected]=useState(0),[prediction,setPrediction]=useState(""),[revealed,setRevealed]=useState(false),[explored,setExplored]=useState<number[]>([]);
 const [traceSpeed,setTraceSpeed]=useState(DEFAULT_SCENE_SPEED);
 const playback=useScenePlayback(cases[selected]?.trace?.length??0,traceSpeed,revealed);
 const traceIndex=playback.index;
 const exposed=useRef(new Set<number>());
 const [previouslyExposed,setPreviouslyExposed]=useState(false);
 const [observed,setObserved]=useState<PracticeResult|null>(null),[runError,setRunError]=useState(""),[running,setRunning]=useState(false);
 const activeRun=useRef<AbortController|null>(null);
 const [draft,setDraft]=useState(cases[0]?.code??""),[stdin,setStdin]=useState(cases[0]?.stdin??""),[phase,setPhase]=useState(""),[editableRun,setEditableRun]=useState(false);
 useEffect(()=>()=>{activeRun.current?.abort();activeRun.current=null},[]);
 const cancelRun=()=>{activeRun.current?.abort();activeRun.current=null;setRunning(false);setPhase("");setObserved(null);setRunError("")};
 const current=cases[selected];
 if(!current)return null;
 const select=(i:number)=>{cancelRun();setDraft(cases[i]?.code??"");setStdin(cases[i]?.stdin??"");setSelected(i);playback.reset();setPrediction("");setRevealed(false);setPreviouslyExposed(false)};
 const normalize=current.exactOutput?(v:string)=>v.replace(/\r\n/g,"\n").replace(/\n$/,""):normalizeTeachingOutput;
 const matches=normalize(prediction)===normalize(current.illustrative_output);
 const traceFrame=revealed?current.trace?.[traceIndex]:undefined;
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
 const execute=async(editable=false)=>{
  if(!language||!browserCompilerEnabled(language)||activeRun.current||(editable?!draft.trim():!canRun))return;
  const controller=new AbortController();activeRun.current=controller;
  setRunning(true);setEditableRun(editable);setObserved(null);setRunError("");setPhase("connecting");
  try{const result=editable?await runBrowserCode(language,draft,stdin,controller.signal,undefined,value=>{if(activeRun.current===controller&&!controller.signal.aborted)setPhase(value)},undefined,undefined,false,true):await runBrowserCode(language,current.code,current.stdin??"",controller.signal);
   if(activeRun.current===controller&&!controller.signal.aborted){exposed.current.add(selected);setObserved(result)};
  }catch(error){if(activeRun.current===controller&&!controller.signal.aborted)setRunError(error instanceof Error?error.message:"Practice compiler unavailable.");}
  finally{if(activeRun.current===controller){activeRun.current=null;setRunning(false);}}
 };
 return <section aria-label="Compare runnable teaching cases" className="my-4 space-y-4 rounded-xl border border-[#d7e5dc] bg-[#ffffff] p-3 text-[#17231c] sm:p-5">
  <header><p className="font-mono text-xs text-[#146b43]">EXPLORE / PREDICT / COMPARE</p><h3 className="mt-1 text-lg font-semibold">{title??"Change the example"}</h3><p className="mt-2 text-xs font-medium text-emerald-800">{explored.length} / {cases.length} variants predicted correctly in this session</p><p className="mt-1 text-sm">Choose a case. Inspect the changed code, predict its output and compare with the authored explanation.</p></header>
  <div className="flex flex-wrap gap-2" role="group" aria-label="Example variants">{cases.map((item,i)=><button type="button" key={item.label} aria-pressed={selected===i} onClick={()=>select(i)} className={`min-h-11 rounded-lg border px-3 py-2 text-sm ${selected===i?"border-[#146b43] bg-[#edf6ef] font-semibold":"border-[#d7e5dc]"}`}>{explored.includes(i)?"✓ ":""}{item.label}</button>)}</div>
  <pre className="overflow-x-auto rounded-lg bg-[#17231c] p-3 text-xs leading-6 text-[#ffffff]"><code>{codeLines.map((line,i)=><span key={i} aria-current={traceFrame?.line===i+1?"step":undefined} className={"block whitespace-pre "+(traceFrame?.line===i+1?"bg-[#805329] text-white":changed[i]?"bg-[#235a3d] text-white":"")}><span aria-hidden="true" className="mr-3 inline-block w-6 select-none text-right text-slate-400">{i+1}</span>{line||" "}</span>)}</code></pre>
  {current.stdin!==undefined&&<div className="space-y-1"><p className="text-xs font-semibold">Standard input (escaped line separators)</p><pre className="overflow-x-auto rounded border p-2 font-mono text-xs">{JSON.stringify(current.stdin)}</pre></div>}
  {selected!==0&&changed.some(Boolean)&&<p className="text-xs font-medium text-emerald-800">Highlighted lines differ from the first example. Compare what changed before predicting.</p>}<label className="block text-sm font-medium">Your predicted output<textarea value={prediction} onChange={e=>{setPrediction(e.target.value);playback.reset();setRevealed(false)}} rows={2} placeholder="Write the output here" spellCheck={false} className="mt-2 block w-full rounded-lg border border-[#d7e5dc] bg-white p-3 font-mono text-sm"/></label>
  <button type="button" onClick={compare} className="min-h-11 rounded-lg border border-[#17231c] bg-[#dcefe0] px-4 py-2 text-sm font-semibold">{attempted?"Compare prediction":"Reveal teaching result"}</button>
  {revealed&&<div className="space-y-2 rounded-lg border border-[#d7e5dc] bg-[#edf6ef] p-3 motion-safe:animate-[appear_180ms_ease-out]" aria-live="polite"><p className="text-sm font-semibold">{attempted?(matches?(previouslyExposed?"Matches the authored output. This example was already revealed; comparison is practice only.":"Correct prediction."):"Not quite. Compare your prediction with the authored output."):"Authored example output"}</p><pre className="overflow-x-auto whitespace-pre-wrap rounded bg-[#ffffff] p-2 font-mono text-sm">{current.illustrative_output}</pre>{attempted&&!matches&&<pre className="overflow-x-auto whitespace-pre-wrap rounded border bg-white p-2 font-mono text-xs">Your prediction: {prediction}</pre>}<p className="text-sm leading-relaxed">{current.reasoning}</p></div>}
  {traceFrame&&current.trace&&<section aria-label="Authored state trace" className="space-y-3 rounded-lg border border-[#d7e5dc] bg-[#f7f9f6] p-3">
   <div className="flex flex-wrap items-center justify-between gap-2"><h4 className="font-semibold">Line {traceFrame.line} · {traceFrame.title}</h4><span className="text-xs">Step {traceIndex+1} of {current.trace.length}</span></div>
   {traceFrame.input&&<div className="rounded border bg-white p-3">
    <p className="mb-2 text-xs font-semibold">Input stream · cursor at character {traceFrame.input.cursor}</p>
    <div className="flex flex-wrap items-stretch gap-1 font-mono text-xs" aria-label="Input characters">
     {inputCharacters(traceFrame.input.text,traceFrame.input.cursor).map(({character,index,offset,consumed,current})=><span key={offset} aria-label={`Character ${index} at UTF-16 offset ${offset}: ${JSON.stringify(character)} (${consumed?"consumed":"unread"})`} className={`relative rounded border px-2 py-1 ${consumed?"bg-[#dcefe0] text-[#28553b]":"bg-white"} ${current?"border-l-4 border-l-amber-700":""}`}>{character==="\n"?"LF":character==="\r"?"CR":character===" "?"SP":character}</span>)}
     {traceFrame.input.cursor===traceFrame.input.text.length&&<span className="border-l-4 border-amber-700 px-2 py-1">EOF</span>}
    </div><p className="mt-2 text-xs">Green = consumed · brown left edge = next read position</p>
   </div>}
   {traceFrame.pairs&&<div className="overflow-x-auto rounded border bg-white p-3">
    <p className="mb-2 text-xs font-semibold">Pair map (row i, column j)</p>
    {traceFrame.pairs.size===0?<p className="text-sm">No positions; no valid pairs.</p>:<table className="border-separate border-spacing-1 text-center font-mono text-xs"><thead><tr><th scope="col">i / j</th>{Array.from({length:traceFrame.pairs.size},(_,j)=><th scope="col" key={j}>{j}</th>)}</tr></thead><tbody>{Array.from({length:traceFrame.pairs.size},(_,i)=><tr key={i}><th scope="row">{i}</th>{Array.from({length:traceFrame.pairs!.size},(_,j)=>{
     const pair=`(${i},${j})`,p=traceFrame.pairs!;
     const status=i>=j?"Excluded":p.missing.includes(pair)?"Missing":p.visited.includes(pair)?"Visited":"Pending";
     return <td key={j} aria-label={`Pair ${pair}: ${status}`} className={`h-9 min-w-9 rounded border ${p.active===pair?"ring-2 ring-amber-700":""} ${status==="Visited"?"bg-[#dcefe0]":status==="Missing"?"bg-[#fff0e5] text-[#8b3518]":status==="Excluded"?"bg-slate-100 text-slate-500":"bg-white"}`}>{status==="Visited"?"✓":status==="Missing"?"×":status==="Excluded"?"—":"·"}</td>;
    })}</tr>)}</tbody></table>}
    <p className="mt-2 text-xs">✓ visited · × missing boundary · · pending · — excluded</p>
   </div>}
   <dl className="grid grid-cols-2 gap-2 sm:grid-cols-3">{traceFrame.state.map(({label,value})=><div key={label} className="rounded border bg-white p-2"><dt className="text-xs text-[#53685b]">{label}</dt><dd className="mt-1 break-words whitespace-pre-wrap font-mono text-sm motion-safe:animate-[appear_180ms_ease-out]">{value}</dd></div>)}</dl>
   <p aria-live={playback.playing?"off":"polite"} className="text-sm">{traceFrame.explanation}</p>
   <div className="flex flex-wrap gap-2"><button type="button" className="min-h-11 rounded border px-3 disabled:opacity-40" disabled={traceIndex===0} onClick={()=>playback.seek(traceIndex-1)}>Previous state</button><button type="button" className="min-h-11 rounded border px-3 disabled:opacity-40" disabled={traceIndex===current.trace!.length-1} onClick={()=>playback.seek(traceIndex+1)}>Next state</button><button type="button" className="min-h-11 rounded border px-3" onClick={playback.toggle}>{playback.playing?"Pause trace":"Play trace"}</button><button type="button" className="min-h-11 rounded border px-3" onClick={playback.reset}>Replay from start</button><label className="flex items-center gap-2 text-xs">Trace speed <select className="rounded border p-2" value={traceSpeed} onChange={e=>setTraceSpeed(Number(e.target.value))}>{SCENE_SPEEDS.map(speed=><option key={speed} value={speed}>{speed}×</option>)}</select></label></div>
   <input aria-label="Jump to teaching state" className="w-full accent-emerald-800" type="range" min={0} max={current.trace.length-1} value={traceIndex} onChange={e=>playback.seek(Number(e.target.value))}/>
   <p className="text-xs">Authored simulation of this example, not a live runtime trace.</p>
  </section>}
  {canRun&&<div className="space-y-3 rounded-lg border border-[var(--bc-border)] p-3">
   <p className="text-xs">Predict before running if you want to check your first prediction. Running first is assisted exploration.</p>
   <div className="flex flex-wrap gap-2"><button type="button" disabled={running} onClick={()=>void execute()} className="min-h-11 rounded-lg border border-[var(--bc-border)] bg-[var(--bc-brand-soft)] px-4 py-2 text-sm font-semibold">{running?"Running example…":"Run actual example"}</button>{running&&!editableRun&&<button type="button" onClick={cancelRun} className="min-h-11 px-3 text-sm">Cancel run</button>}</div>
   {!editableRun&&runError&&<p role="alert" className="text-sm text-rose-700">{runError}</p>}
   {!editableRun&&observed&&<div role="status" className="space-y-2"><p className="text-sm font-semibold">Observed compiler result</p><pre className="overflow-x-auto whitespace-pre-wrap rounded bg-[#17231c] p-3 text-xs text-white">{observed.stdout||"(no stdout)"}</pre>{(observed.stderr||observed.compile_error)&&<pre className="whitespace-pre-wrap text-xs text-rose-800">{observed.compile_error||observed.stderr}</pre>}<TeachingOutputComparison expected={current.illustrative_output} actual={observed.stdout} exact={current.exactOutput} failed={!observed.success} truncated={observed.output_truncated}/></div>}
  </div>}
  {language&&supportsBrowserLanguage(language)&&<section aria-label="Run and modify the example" className="space-y-3 border-t border-[#d7e5dc] pt-4">
    <h4 className="font-semibold text-sm">Try the real compiler</h4>
    {browserCompilerEnabled(language)?<><label className="block text-sm">Editable source<textarea aria-label="Editable teaching source" value={draft} onChange={e=>{cancelRun();setDraft(e.target.value);}} rows={8} maxLength={120000} spellCheck={false} className="mt-2 w-full rounded-lg border border-[#d7e5dc] bg-white p-3 font-mono text-xs"/></label>
      <label className="block text-sm">Standard input (optional)<textarea aria-label="Teaching standard input" value={stdin} onChange={e=>{cancelRun();setStdin(e.target.value);}} maxLength={50000} rows={2} className="mt-2 w-full rounded-lg border border-[#d7e5dc] p-3 font-mono text-xs"/></label>
      <div className="flex flex-wrap gap-2">
        <button type="button" disabled={running||!draft.trim()} onClick={()=>void execute(true)} className="min-h-11 rounded-lg bg-[#146b43] px-4 text-sm font-semibold text-white disabled:opacity-50">Run example</button>
        {running&&editableRun&&<button type="button" onClick={()=>{cancelRun();setRunError("Run cancelled.");}} className="min-h-11 rounded-lg border px-3 text-sm">Cancel run</button>}
        <button type="button" onClick={()=>{cancelRun();setDraft(current.code);setStdin(current.stdin??"");}} className="min-h-11 rounded-lg border px-3 text-sm">Reset source</button>
      </div>
      {editableRun&&phase&&<p role="status" className="text-sm">Compiler: {phase}</p>}
      {editableRun&&runError&&<p role="alert" className="text-sm text-red-700">{runError}</p>}
      {editableRun&&observed&&<div className="space-y-2" role="status"><p className="font-semibold text-sm">{observed.success?"Actual browser output":"Actual browser run did not succeed"}</p><pre className="whitespace-pre-wrap overflow-x-auto rounded bg-[#17231c] p-3 font-mono text-xs text-white">{observed.stdout||"(no standard output)"}</pre>
      {(observed.stderr||observed.compile_error)&&<pre className="whitespace-pre-wrap overflow-x-auto rounded bg-red-50 p-3 text-xs text-red-800">{[observed.compile_error,observed.stderr].filter(Boolean).join("\n")}</pre>}
      {stdin===(current.stdin??"")?<TeachingOutputComparison expected={current.illustrative_output} actual={observed.stdout} exact={current.exactOutput} failed={!observed.success} truncated={observed.output_truncated}/>:<p className="text-xs">Input changed. The authored output applies to the original input; no reference comparison is available for this run.</p>}
      {observed.trace?.evidence==="runtime-trace"&&observed.trace.events.length>0?<Suspense fallback={<p>Loading runtime events…</p>}><RuntimeTheatre trace={observed.trace}/></Suspense>:<p className="text-xs">The runtime did not supply a supported event trace. Output is shown without invented events.</p>}</div>}
    </>:<p className="text-sm">The browser compiler is not configured here. You can still compare the authored example.</p>}
  </section>}
  <p className="text-xs">{canRun?"The isolated browser compiler provides practice observations, not verified assessments.":"These are authored examples, not a live compiler."} Prediction and comparison are formative only and do not award mastery or XP.</p>
 </section>;
}
