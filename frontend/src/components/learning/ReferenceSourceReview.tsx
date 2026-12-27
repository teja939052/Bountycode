import {lazy,Suspense,useState} from "react";
const CodeTracer=lazy(()=>import("./CodeTracer"));
export type ReferenceAnswer={id:string;version:string;answer:string;answer_key:string;explanation:string;reference_implementations:Record<string,string>;reference_code:string;reference_analysis?:Record<string,unknown>};
export function matchesReference(answer:ReferenceAnswer,detail:{id:string;version:string}):boolean{
 return answer.id===detail.id&&answer.version===detail.version;
}
export default function ReferenceSourceReview({answer}:{answer:ReferenceAnswer}){
 const code=answer.reference_implementations?.python,analysis=answer.reference_analysis?.python;
 const [open,setOpen]=useState(false);
 if(typeof code!=="string"||!code.trim()||!analysis)return null;
 return <section className="space-y-3"><button type="button" aria-expanded={open} onClick={()=>setOpen(v=>!v)} className="rounded-lg border px-3 py-2 text-sm">{open?"Close Python source map":"Explore Python source structure"}</button>{open&&<Suspense fallback={<p role="status">Opening source map…</p>}><CodeTracer code={code} language="python" providedTrace={analysis}/></Suspense>}</section>;
}
