import {useState} from "react";
import TeachingCaseLab,{type TeachingCase} from "./TeachingCaseLab";

export const LANGUAGE_IDS = ["c","cpp","python","java"] as const;
export type TeachingLanguage = typeof LANGUAGE_IDS[number];
export type LanguageLens = {overview:string;library:string;complexity:string;pitfall:string;compile_standard:string;teaching_cases:TeachingCase[]};
export type LanguageLenses = Record<TeachingLanguage,LanguageLens>;
export const languageLabels:Record<TeachingLanguage,string>={c:"C",cpp:"C++",python:"Python",java:"Java"};

export function resolveTeachingLanguage(preference:string|undefined, fallback:TeachingLanguage="cpp"):TeachingLanguage {
 const normalized=(preference??"").trim().toLowerCase();
 const value=normalized==="c++"?"cpp":normalized==="py"?"python":normalized;
 return LANGUAGE_IDS.includes(value as TeachingLanguage)?value as TeachingLanguage:fallback;
}

/** Local comparison only. Saved preference and canonical evidence remain server-owned. */
export default function LanguageTeachingLab({lenses,preferredLanguage,contrast=false}:{lenses:LanguageLenses;preferredLanguage?:string;contrast?:boolean}){
 const [override,setOverride]=useState<TeachingLanguage|null>(null);
 const language=override??resolveTeachingLanguage(preferredLanguage);
 const lens=lenses[language];
 if(!lens)return <p role="alert">The teaching examples for this language are unavailable.</p>;
 return <section aria-label="Language-specific implementation" className="my-4 space-y-4">
  <div className="rounded-xl border border-[#d7e5dc] bg-[#ffffff] p-4 text-[#17231c]">
   <div className="flex flex-wrap items-center justify-between gap-2">
    <h3 className="font-semibold">Implement it in {languageLabels[language]}</h3>
    <label className="text-sm">Compare language <select aria-label="Compare language" value={language} onChange={e=>setOverride(resolveTeachingLanguage(e.target.value))} className="ml-2 rounded border border-[#d7e5dc] bg-white p-2">
      {LANGUAGE_IDS.map(id=><option key={id} value={id}>{languageLabels[id]}</option>)}
    </select></label>
   </div>
   <p className="mt-3 text-sm leading-relaxed">{lens.overview}</p>
   <dl className="mt-3 space-y-2 text-sm"><div><dt className="font-semibold">Library and operations</dt><dd>{lens.library}</dd></div><div><dt className="font-semibold">Cost model</dt><dd>{lens.complexity}</dd></div><div><dt className="font-semibold">Common mistake</dt><dd>{lens.pitfall}</dd></div></dl>
   <p className="mt-3 text-xs">Comparison changes this example only, not your saved study preference or progress.</p>
  </div>
  <TeachingCaseLab key={language} cases={lens.teaching_cases} contrast={contrast} language={language}/>
 </section>;
}
