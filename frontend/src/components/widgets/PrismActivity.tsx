import { useEffect, useRef, useState } from "react";
import api from "@/services/api";
import { Button } from "@/components/design-system/Button";
import VisualReplay from "@/components/learning/VisualReplay";
import {prismFrames,type PrismView} from "@/components/learning/prismReplay";
import GuideCreature from "@/components/learning/GuideCreature";
import PercentageScene from "@/components/learning/PercentageScene";

type Step = {
  id: string;
  title: string;
  content?: string;
  prompt?: string;
  options?: Array<{id: string; text: string}>;
  hints?: string[];
  simulation_parameters?: Record<string, unknown>;
};
const isRecord = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v);
const isPublicDatum = (v: unknown): boolean =>
  v === null || ["string", "number", "boolean"].includes(typeof v) ||
  (Array.isArray(v) && v.every(isPublicDatum));
const isPublicModelKey = (k: string): boolean =>
  !/(^|_)(answer|solution|correct|expected|rationale|trace|annotation|status|result|interpretation|outcome)(_|$)/i.test(k);
const label = (k: string) => k.replace(/_/g, " ");
function Datum({value}: {value: unknown}) {
  if (Array.isArray(value)) return <ul className="space-y-1">{value.map((item,i) => <li key={i}><Datum value={item}/></li>)}</ul>;
  if (isRecord(value)) return <dl className="space-y-1">{Object.entries(value).map(([k,v]) => <div key={k}><dt className="text-xs text-text-muted">{label(k)}</dt><dd><Datum value={v}/></dd></div>)}</dl>;
  return <span>{String(value ?? "")}</span>;
}
function Visual({view}: {view: PrismView}) {
  const {frames,extra}=prismFrames(view);
  return <div className="space-y-3">
    {view.kind!=="percentage" && frames.length>0 && <VisualReplay frames={frames} extra={extra} extraLabels={view.contrasts?.map(c=>c.label)??["Contrast case"]} title="Explore the model"/>}
    {view.kind==="constraint" && <p>{view.count} valid arrangement(s). {Number(view.count)>8?"Showing the first eight.":""}{view.contrasts?.map(c=>` ${c.label}: ${c.count} valid arrangement(s).`)}{!view.contrasts?.length&&view.contrast_count!=null?" Contrast: "+view.contrast_count+" valid arrangements.":""}</p>}
    {view.kind==="percentage" && <PercentageScene nodes={view.nodes??[]} edges={view.edges??[]}/>}
    {view.message && <p>{view.message}</p>}
  </div>;
}
/** Shared LessonLab formative widget. No client-side grading or mastery writes. */
export default function PrismActivity({step,sessionId,studentId,stepIndex,revision,onRevision,onAdvance}:{step:Step;sessionId:string;studentId:string;stepIndex:number;revision:number;onRevision:(revision:number)=>void;onAdvance:()=>void}) {
  const [response,setResponse] = useState("");
  const [choice,setChoice] = useState("");
  const [numeric,setNumeric]=useState("");
  const [span,setSpan]=useState<{start:number;end:number;quote:string}|null>(null);
  const [anchor,setAnchor]=useState<number|null>(null);
  const [view,setView] = useState<PrismView|null>(null);
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(true);
  const lock = useRef(false);
  const draft = useRef<{id:string; action:string; response:string; choice:string; evidence:string;numeric:string; revision:number}|null>(null);
  useEffect(()=>{
    let active=true;
    api.lessonRuntime.getSimulationView(sessionId,studentId,step.id).then(r=>{
      if(active) {setView(r.view as unknown as PrismView); if(typeof r.view.revision==="number") onRevision(r.view.revision);}
    }).catch(()=>{}).finally(()=>{if(active)setBusy(false);});
    return ()=>{active=false;};
  },[sessionId,studentId,step.id]);
  const act = async(action: "prism_commit"|"prism_continue"|"prism_probe"|"prism_retest")=>{
    if(lock.current) return;
    lock.current=true; setBusy(true);setError("");
    const prev=draft.current;
    const evidence=JSON.stringify(span);
    const ticket=prev && prev.action===action && prev.response===response && prev.choice===choice && prev.evidence===evidence && prev.numeric===numeric ? prev : {id:crypto.randomUUID(),action,response,choice,evidence,numeric,revision};
    draft.current=ticket;
    try {
      const result=await api.lessonRuntime.submitInteraction(sessionId,studentId,action,{
        submission_id:ticket.id,prism_step_id:step.id,expected_step_index:stepIndex,expected_revision:ticket.revision,
        ...(numeric && action!=="prism_continue"?{prism_numeric:numeric}:{}),
        ...(action==="prism_commit"?{prism_response:response,...(choice?{selected_option_id:choice}:{}),...(span?{prism_evidence_start:span.start,prism_evidence_end:span.end,prism_evidence_quote:span.quote}:{})}:{})
      });
      if(typeof result.revision==="number") onRevision(result.revision);
      if(action==="prism_continue" && (result.next_state==="transitioning" || result.next_state==="completed")){onAdvance();return;}
      const r=await api.lessonRuntime.getSimulationView(sessionId,studentId,step.id);
      setView(r.view as unknown as PrismView);
      draft.current=null;setNumeric("");
    } catch(e){setError(e instanceof Error?e.message:"Unable to save. Retry or reload to recover your session.");}
    finally{lock.current=false;setBusy(false);}
  };
  const params=step.simulation_parameters ?? {};
  const input=isRecord(params.model_inputs)?params.model_inputs:Object.fromEntries(Object.entries(params).filter(([k])=>["base_value","first_change","second_change","final_value","unit"].includes(k)));
  const evidenceSource=params.presentation_recipe==="language_evidence"?[input.passage,input.sentence,input.message,params.stimulus].find((v):v is string=>typeof v==="string"&&!!v):undefined;
  const numericRequired=step.title==="Predict"&&params.problem_type==="successive_percentage";
  const evidenceRequired=!!evidenceSource&&step.title==="Discover";
  const tokens=evidenceSource?Array.from(evidenceSource.matchAll(/\S+/g),m=>({text:m[0],start:m.index!,end:m.index!+m[0].length})):[];
  const selectEvidence=(i:number)=>{if(busy||view||!evidenceSource)return;if(anchor===null){setAnchor(i);setSpan({start:tokens[i].start,end:tokens[i].end,quote:evidenceSource.slice(tokens[i].start,tokens[i].end)});}else{const start=tokens[Math.min(anchor,i)].start,end=tokens[Math.max(anchor,i)].end;setSpan({start,end,quote:evidenceSource.slice(start,end)});setAnchor(null);}};
  const shown=Object.entries(input).filter(([k,v])=>!["model_key","model_name","presentation_recipe"].includes(k) && isPublicModelKey(k) && isPublicDatum(v));
  return <section className="prism-workspace">
    <div className="prism-paper space-y-4">
    {step.content&&step.content!==step.prompt&&<p className="text-sm">{step.content}</p>}
    <p className="font-medium">{step.prompt}</p>
    {evidenceSource&&!view&&<div className="space-y-2"><p className="text-xs font-semibold">Select the first and last word of the evidence you used.</p><div className="flex flex-wrap gap-1" role="group" aria-label="Select evidence span">{tokens.map((t,i)=><button type="button" disabled={busy} key={t.start} aria-pressed={Boolean(span&&t.start>=span.start&&t.end<=span.end)} className={span&&t.start>=span.start&&t.end<=span.end?"prism-evidence-mark":"rounded border border-border px-1.5"} onClick={()=>selectEvidence(i)}>{t.text}</button>)}</div>{span&&<p className="text-sm" aria-live="polite">Selected: {span.quote}</p>}<button type="button" className="text-sm underline" disabled={busy} onClick={()=>{setSpan(null);setAnchor(null)}}>Clear selection</button>{anchor!==null&&<button type="button" className="ml-3 text-sm underline" onClick={()=>setAnchor(null)}>Use selected word</button>}</div>}
    {!!shown.length && <dl className="grid sm:grid-cols-2 gap-3">{shown.map(([k,v])=><div key={k} className="rounded-lg bg-slate-50 p-3"><dt className="text-xs text-text-muted capitalize">{label(k)}</dt><dd className="text-sm"><Datum value={v}/></dd></div>)}</dl>}
    </div>
    <div className="prism-paper space-y-4">
    <div className="prism-coach"><GuideCreature state={busy?"thinking":"idle"}/><div><strong>Cresnel</strong><p className="text-sm">{view?"Compare your reasoning with the model.":"Commit your own reasoning before exploring the model."}</p></div></div>
    {!view ? <>
      {step.options?.length ? <fieldset className="space-y-2"><legend className="font-medium">Choose an answer</legend>{step.options.map(o=><label key={o.id} className="flex gap-2 items-center border border-border rounded-lg p-3"><input type="radio" name={step.id} value={o.id} checked={choice===o.id} onChange={()=>setChoice(o.id)}/>{o.text}</label>)}</fieldset>:null}
      {numericRequired&&<label className="block text-sm font-medium">Predicted final amount<input className="mt-2 w-full rounded border border-border p-2" inputMode="decimal" value={numeric} onChange={e=>setNumeric(e.target.value)} disabled={busy}/></label>}
      <label className="block text-sm font-medium">Your reasoning<textarea className="mt-2 w-full rounded-lg border border-border p-3" rows={3} maxLength={1000} value={response} onChange={e=>setResponse(e.target.value)} disabled={busy}/></label>
      <Button disabled={busy || !response.trim() || (!!step.options?.length && !choice) || (evidenceRequired&&!span) || anchor!==null || (numericRequired&&!numeric.trim())} onClick={()=>void act("prism_commit")}>Commit response and explore</Button>
    </>:<>
      <p className="text-sm text-text-secondary">Response saved. This is formative practice, not an independent assessment.</p>
      <Visual view={view}/>
      {view.kind==="diagnostic"&&view.diagnostic&&<fieldset className="space-y-2"><legend>{view.diagnostic.prompt}</legend>{view.diagnostic.options.map(v=><label key={v} className="flex gap-2"><input type="radio" name="base-probe" value={v} checked={numeric===v} onChange={()=>setNumeric(v)} disabled={busy}/> {v}</label>)}<Button disabled={busy||!numeric} onClick={()=>void act("prism_probe")}>Check reasoning</Button></fieldset>}
      {view.kind==="repair"&&view.retest&&<div className="space-y-2"><p>New practice: start at {view.retest.base}; apply changes {view.retest.rates.join("%, ")}% in order.</p><label className="block">New final amount<input inputMode="decimal" className="mt-2 w-full rounded border border-border p-2" value={numeric} onChange={e=>setNumeric(e.target.value)} disabled={busy}/></label><Button disabled={busy||!numeric.trim()} onClick={()=>void act("prism_retest")}>Compare fresh practice</Button></div>}
      {view.kind!=="diagnostic" && !!step.hints?.length && <details><summary className="cursor-pointer font-medium">Review reasoning hints</summary><ul className="mt-2 space-y-2">{step.hints.map((h,i)=><li key={i}>{h}</li>)}</ul></details>}
      {view.kind!=="diagnostic"&&view.kind!=="repair"&&<Button disabled={busy} onClick={()=>void act("prism_continue")}>Continue</Button>}
    </>}
    {error && <p role="alert" className="text-sm text-rose-700">{error}</p>}
  </div></section>;
}
