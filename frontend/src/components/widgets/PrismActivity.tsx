import { useEffect, useRef, useState } from "react";
import api from "@/services/api";
import { Button } from "@/components/design-system/Button";

type Step = {
  id: string;
  title: string;
  content?: string;
  prompt?: string;
  options?: Array<{id: string; text: string}>;
  hints?: string[];
  simulation_parameters?: Record<string, unknown>;
};
type Row = {label: string; value: string};
type PublicView = {
  kind: string; states?: Row[]; contrast?: Row[];
  boards?: Record<string, number>[]; count?: number; contrast_count?: number | null;
  nodes?: Array<{id: string; label: string; value: string; scale: number}>;
  edges?: Array<{from: number; to: number; rate: string; base: string; delta: string}>;
  message?: string;
};
const isRecord = (v: unknown): v is Record<string, unknown> => !!v && typeof v === "object" && !Array.isArray(v);
const label = (k: string) => k.replace(/_/g, " ");
function Datum({value}: {value: unknown}) {
  if (Array.isArray(value)) return <ul className="space-y-1">{value.map((item,i) => <li key={i}><Datum value={item}/></li>)}</ul>;
  if (isRecord(value)) return <dl className="space-y-1">{Object.entries(value).map(([k,v]) => <div key={k}><dt className="text-xs text-text-muted">{label(k)}</dt><dd><Datum value={v}/></dd></div>)}</dl>;
  return <span>{String(value ?? "")}</span>;
}
function States({rows}: {rows: Row[]}) {
  const [position,setPosition] = useState(0);
  const index = Math.min(position, rows.length - 1);
  if (!rows.length) return null;
  return <div className="space-y-3">
    <ol className="space-y-2" aria-label="Calculation trace">
      {rows.slice(0,index+1).map((r,i) => <li key={i} className="flex justify-between gap-4 rounded-lg border border-border p-3"><span>{r.label}</span><strong className="font-mono break-all">{r.value}</strong></li>)}
    </ol>
    <div className="flex gap-2 items-center">
      <Button variant="outline" disabled={index===0} onClick={()=>setPosition(index-1)}>Previous</Button>
      <span className="text-xs" aria-live="polite">{index+1} / {rows.length}</span>
      <Button variant="outline" disabled={index===rows.length-1} onClick={()=>setPosition(index+1)}>Next state</Button>
    </div>
  </div>;
}
function Visual({view}: {view: PublicView}) {
  if (view.kind === "quantitative") return <div className="space-y-4"><States rows={view.states ?? []}/>{!!view.contrast?.length && <section><h4 className="font-semibold mb-2">Contrast case</h4><States rows={view.contrast}/></section>}</div>;
  if (view.kind === "percentage") return <div className="space-y-3">
    {(view.nodes ?? []).map(n=><div key={n.id}><div className="flex justify-between"><span>{n.label}</span><strong>{n.value}</strong></div><div className="h-3 rounded bg-slate-100"><div className="h-3 rounded bg-primary transition-all motion-reduce:transition-none" style={{width: (100*n.scale)+"%"}}/></div></div>)}
    {(view.edges ?? []).map(e=><p key={e.to} className="text-sm">Base {e.base} × {e.rate}% = {e.delta} change</p>)}
  </div>;
  if (view.kind === "constraint") return <div className="space-y-3"><p>{view.count} valid arrangement(s). {view.count! > 8 ? "Showing the first eight." : ""}</p>
    {(view.boards ?? []).map((board,i)=><div className="flex flex-wrap gap-2" key={i}>{Object.entries(board).sort((a,b)=>a[1]-b[1]).map(([entity,seat])=><div key={seat} className="border border-border rounded-lg px-3 py-2 text-center"><div className="text-xs text-text-muted">{seat}</div><strong>{entity}</strong></div>)}</div>)}
    {view.contrast_count != null && <p>Contrast case: {view.contrast_count} valid arrangements.</p>}</div>;
  return <p>{view.message}</p>;
}
/** Shared LessonLab formative widget. No client-side grading or mastery writes. */
export default function PrismActivity({step,sessionId,studentId,onAdvance}:{step:Step;sessionId:string;studentId:string;onAdvance:()=>void}) {
  const [response,setResponse] = useState("");
  const [choice,setChoice] = useState("");
  const [view,setView] = useState<PublicView|null>(null);
  const [error,setError] = useState("");
  const [busy,setBusy] = useState(true);
  const lock = useRef(false);
  const draft = useRef<{id:string; action:string; response:string; choice:string}|null>(null);
  useEffect(()=>{
    let active=true;
    api.lessonRuntime.getSimulationView(sessionId,studentId,step.id).then(r=>{
      if(active) setView(r.view as unknown as PublicView);
    }).catch(()=>{}).finally(()=>{if(active)setBusy(false);});
    return ()=>{active=false;};
  },[sessionId,studentId,step.id]);
  const act = async(action: "prism_commit"|"prism_continue")=>{
    if(lock.current) return;
    lock.current=true; setBusy(true);setError("");
    const prev=draft.current;
    const ticket=prev && prev.action===action && prev.response===response && prev.choice===choice ? prev : {id:crypto.randomUUID(),action,response,choice};
    draft.current=ticket;
    try {
      const result=await api.lessonRuntime.submitInteraction(sessionId,studentId,action,{
        submission_id:ticket.id,prism_step_id:step.id,
        ...(action==="prism_commit"?{prism_response:response,...(choice?{selected_option_id:choice}:{})}:{})
      });
      if(action==="prism_continue" && result.next_state==="transitioning"){onAdvance();return;}
      const r=await api.lessonRuntime.getSimulationView(sessionId,studentId,step.id);
      setView(r.view as unknown as PublicView);
      draft.current=null;
    } catch(e){setError(e instanceof Error?e.message:"Unable to save. Retry or reload to recover your session.");}
    finally{lock.current=false;setBusy(false);}
  };
  const params=step.simulation_parameters ?? {};
  const input=isRecord(params.model_inputs)?params.model_inputs:Object.fromEntries(Object.entries(params).filter(([k])=>["base_value","first_change","second_change","final_value","unit"].includes(k)));
  const shown=Object.entries(input).filter(([k])=>!["model_key","model_name","presentation_recipe"].includes(k));
  return <section className="rounded-xl border border-border bg-white p-4 sm:p-6 space-y-4">
    <p className="font-medium">{step.prompt}</p>
    {!!shown.length && <dl className="grid sm:grid-cols-2 gap-3">{shown.map(([k,v])=><div key={k} className="rounded-lg bg-slate-50 p-3"><dt className="text-xs text-text-muted capitalize">{label(k)}</dt><dd className="text-sm"><Datum value={v}/></dd></div>)}</dl>}
    {!view ? <>
      {step.options?.length ? <fieldset className="space-y-2"><legend className="font-medium">Choose an answer</legend>{step.options.map(o=><label key={o.id} className="flex gap-2 items-center border border-border rounded-lg p-3"><input type="radio" name={step.id} value={o.id} checked={choice===o.id} onChange={()=>setChoice(o.id)}/>{o.text}</label>)}</fieldset>:null}
      <label className="block text-sm font-medium">Your reasoning<textarea className="mt-2 w-full rounded-lg border border-border p-3" rows={3} maxLength={1000} value={response} onChange={e=>setResponse(e.target.value)} disabled={busy}/></label>
      <Button disabled={busy || !response.trim() || (!!step.options?.length && !choice)} onClick={()=>void act("prism_commit")}>Commit response and explore</Button>
    </>:<>
      <p className="text-sm text-text-secondary">Response saved. This is formative practice, not an independent assessment.</p>
      <Visual view={view}/>
      {!!step.hints?.length && <details><summary className="cursor-pointer font-medium">Review reasoning hints</summary><ul className="mt-2 space-y-2">{step.hints.map((h,i)=><li key={i}>{h}</li>)}</ul></details>}
      <Button disabled={busy} onClick={()=>void act("prism_continue")}>Continue</Button>
    </>}
    {error && <p role="alert" className="text-sm text-rose-700">{error}</p>}
  </section>;
}
