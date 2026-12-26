import {useState} from "react";
/** Self-explanation rehearsal, not an interview score or assessment. */
export default function InterviewRecall({practice}:{practice:{prompt:string;reference:string}}){
 const [response,setResponse]=useState(""),[reveal,setReveal]=useState(false);
 return <section className="my-3 space-y-2 rounded-xl border border-emerald-200 bg-[#f7f7ed] p-4">
  <h3 className="font-semibold">Explain it in an interview</h3><label className="block text-sm">{practice.prompt}
   <textarea className="mt-2 block w-full rounded border p-2" rows={3} maxLength={2000} value={response} onChange={e=>setResponse(e.target.value)} placeholder="Explain in your own words first"/>
  </label>
  <button type="button" disabled={!response.trim()} className="rounded border px-3 py-2 text-sm disabled:opacity-50" aria-expanded={reveal} onClick={()=>setReveal(v=>!v)}>{reveal?"Hide reference":"Compare with reference explanation"}</button>
  {reveal&&<p className="text-sm">{practice.reference}</p>}
  <p className="text-xs text-slate-600">Self-review only. No interview grade or mastery credit.</p>
 </section>;
}
