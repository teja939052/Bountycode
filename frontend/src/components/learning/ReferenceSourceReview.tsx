import {lazy,Suspense,useState} from "react";
const CodeTracer=lazy(()=>import("./CodeTracer"));
export type ReferenceAnswer={id:string;version:string;answer:string;answer_key:string;explanation:string;reference_implementations:Record<string,string>;reference_code:string;reference_analysis?:Record<string,unknown>};
export function matchesReference(answer:ReferenceAnswer,detail:{id:string;version:string}):boolean{
 return answer.id===detail.id&&answer.version===detail.version;
}
const supported=["c","cpp","python","java"];
/** Source analysis is available only after the parent receives the authorized reference. */
export default function ReferenceSourceReview({answer}:{answer:ReferenceAnswer}){
 const languages=supported.filter(l=>typeof answer.reference_implementations?.[l]==="string"&&answer.reference_implementations[l].trim());
 const [open,setOpen]=useState(false),[selected,setSelected]=useState("");
 if(!languages.length)return null;
 const language=languages.includes(selected)?selected:languages.includes("python")?"python":languages[0];
 const code=answer.reference_implementations[language],analysis=answer.reference_analysis?.[language];
 return <section className="space-y-3">
  <button type="button" aria-expanded={open} onClick={()=>setOpen(v=>!v)} className="rounded-lg border px-3 py-2 text-sm">{open?"Close source map":"Explore reference source structure"}</button>
  {open&&<><label className="block text-sm">Reference language
   <select className="block w-full rounded border p-2" value={language} onChange={e=>setSelected(e.target.value)}>{languages.map(l=><option key={l} value={l}>{l==="cpp"?"C++":l.toUpperCase()}</option>)}</select>
  </label><p className="text-xs text-slate-600">Inspect the supplied reference, not the hidden judge tests. Source structure does not prove runtime correctness.</p>
  <Suspense fallback={<p role="status">Opening source map…</p>}><CodeTracer key={language} code={code} language={language} providedTrace={analysis}/></Suspense></>}
 </section>;
}
