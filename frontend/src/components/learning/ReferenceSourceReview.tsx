import {lazy,Suspense,useState} from "react";
import {sourceArtifactRun} from "../../utils/dryRunModel.mjs";
const CodeTracer=lazy(()=>import("./CodeTracer"));
const DryRunReplay=lazy(()=>import("./DryRunReplay"));
export type ReferenceAnswer={id:string;version:string;answer:string;answer_key:string;explanation:string;reference_implementations:Record<string,string>;reference_code:string;reference_analysis?:Record<string,unknown>;reference_code_language?:string|null;source_replay?:unknown;question_analysis?:{language:string;trace:unknown}|null};
export function matchesReference(answer:ReferenceAnswer,detail:{id:string;version:string}):boolean{
 return answer.id===detail.id&&answer.version===detail.version;
}
const labels:Record<string,string>={python:"Python",c:"C",cpp:"C++",java:"Java"};
export default function ReferenceSourceReview({answer,questionCode}:{answer:ReferenceAnswer;questionCode?:string}){
 const [open,setOpen]=useState(false),[selected,setSelected]=useState(""),[questionOpen,setQuestionOpen]=useState(false);
 const languages=Object.keys(labels).filter(lang=>{
  const code=answer.reference_implementations?.[lang]??(answer.reference_code_language===lang?answer.reference_code:undefined);
  return typeof code==="string"&&!!code.trim()&&!!answer.reference_analysis?.[lang];
 });
 const language=languages.includes(selected)?selected:languages[0];
 const code=language?(answer.reference_implementations?.[language]??answer.reference_code):"";
 const analysis=language?answer.reference_analysis?.[language]:undefined;
 const replay=sourceArtifactRun(answer.source_replay);
 const questionMap=typeof questionCode==="string"&&questionCode.trim()&&answer.question_analysis&&Object.hasOwn(labels,answer.question_analysis.language)?answer.question_analysis:null;
 if(!language&&!replay&&!questionMap)return null;
 return <section className="space-y-3" aria-label="Source reference visuals">
  {replay&&<Suspense fallback={<p role="status">Opening source walkthrough…</p>}><DryRunReplay run={replay} sourceArtifact/></Suspense>}
  {questionMap&&<div className="space-y-3"><button type="button" aria-expanded={questionOpen} className="rounded-lg border px-3 py-2 text-sm" onClick={()=>setQuestionOpen(v=>!v)}>{questionOpen?"Close question source map":"Review the original question source"}</button>
   {questionOpen&&<Suspense fallback={<p role="status">Opening question source map…</p>}><CodeTracer code={questionCode!} language={questionMap.language} providedTrace={questionMap.trace} allowObservation={false}/></Suspense>}
  </div>}
  {language&&<div className="space-y-3"><button type="button" aria-expanded={open} onClick={()=>setOpen(v=>!v)} className="rounded-lg border px-3 py-2 text-sm">{open?"Close reference source map":"Explore reference source structure"}</button>
   {open&&<><div role="group" aria-label="Reference source language" className="flex flex-wrap gap-2">{languages.map(lang=><button key={lang} type="button" aria-pressed={lang===language} onClick={()=>setSelected(lang)} className={"rounded border px-3 py-2 text-sm "+(lang===language?"bg-emerald-50 border-emerald-700":"")}>{labels[lang]}</button>)}</div>
    <Suspense fallback={<p role="status">Opening source map…</p>}><CodeTracer key={language} code={code} language={language} providedTrace={analysis} allowObservation={false}/></Suspense></>}
   </div>}
 </section>;
}
