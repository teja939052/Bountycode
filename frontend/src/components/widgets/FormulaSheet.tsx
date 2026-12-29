import {useState} from 'react';
import {Copy,Search} from 'lucide-react';

interface FormulaEntry {name:string;formula:string;description:string;category:string;example?:string}
interface FormulaSheetProps {skillId?:string;formulas:FormulaEntry[];category?:string;title?:string}
export default function FormulaSheet({formulas=[],category,title='Formula sheet'}:FormulaSheetProps){
 const [search,setSearch]=useState(''),[group,setGroup]=useState(''),[feedback,setFeedback]=useState('');
 const groups=Array.from(new Set(formulas.filter(f=>!category||f.category===category).map(f=>f.category)));
 const filtered=formulas.filter(f=>(!category||f.category===category)&&(!group||f.category===group)&&[f.name,f.formula,f.description,f.category].some(v=>v.toLowerCase().includes(search.trim().toLowerCase())));
 async function copy(){try{await navigator.clipboard.writeText(filtered.map(f=>[f.name,f.formula,f.description,f.example?'Example: '+f.example:''].filter(Boolean).join('\n')).join('\n\n'));setFeedback('Copied '+filtered.length+' entries.')}catch{setFeedback('Copy unavailable. Select the text to copy manually.');}}
 return <section className="bc-reference-sheet rounded-xl border bg-white p-4 sm:p-5">
 <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="font-semibold text-lg">{title}</h3><button type="button" className="inline-flex items-center gap-2 rounded-md border px-3 py-2 text-sm" onClick={()=>void copy()} disabled={!filtered.length}><Copy size={16}/> Copy visible entries</button></div>
 <div className="mt-4 flex flex-wrap gap-3"><label className="min-w-40 flex-1 text-sm"><span className="sr-only">Search reference sheet</span><span className="flex items-center gap-2 rounded-lg border px-3"><Search size={16}/><input className="min-w-0 flex-1 bg-transparent py-2.5 outline-none" value={search} onChange={e=>{setSearch(e.target.value);setFeedback('')}} placeholder="Search formulas or rules"/></span></label><label className="text-sm"><span className="sr-only">Reference category</span><select value={group} onChange={e=>{setGroup(e.target.value);setFeedback('')}} className="rounded-lg border bg-white p-2.5"><option value="">All categories</option>{groups.map(g=><option key={g}>{g}</option>)}</select></label></div>
 <p role="status" className="mt-2 text-xs text-slate-600">{feedback||filtered.length+' matching entries'}</p>
 <div className="mt-4 grid gap-3 sm:grid-cols-2">{filtered.map(f=><article className="bc-reference-entry rounded-lg border p-3" key={f.category+':'+f.name}><p className="text-xs text-slate-600">{f.category}</p><h4 className="mt-1 font-semibold text-sm">{f.name}</h4><p className="bc-reference-equation mt-2 rounded-md p-2 text-sm font-medium break-words">{f.formula}</p><p className="mt-2 text-sm text-slate-700">{f.description}</p>{f.example&&<p className="mt-2 text-xs text-slate-600">Example: {f.example}</p>}</article>)}</div>{!filtered.length&&<p className="mt-3 text-sm text-slate-600">No matching entries.</p>}
 </section>
}
