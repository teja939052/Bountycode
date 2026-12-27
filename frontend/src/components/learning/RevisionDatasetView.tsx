import VisualState from "./VisualState";
type Data=Record<string,unknown>;
const isRecord=(value:unknown):value is Data=>!!value&&typeof value==="object"&&!Array.isArray(value);
const atom=(v:unknown)=>v===null||typeof v==="string"||typeof v==="number"||typeof v==="boolean";
const show=(v:unknown)=>v===null?"NULL":String(v);
function Table({name,data}:{name:string;data:Data}){
 const columns=data.columns,rows=data.rows;
 if(!Array.isArray(columns)||!columns.length||columns.length>24||!columns.every(c=>typeof c==="string")||!Array.isArray(rows)||rows.length>100||!rows.every(r=>Array.isArray(r)&&r.length===columns.length&&r.every(atom)))return null;
 return <section className="space-y-2"><div className="overflow-x-auto rounded-lg border"><table className="w-full text-sm text-left"><caption className="bg-slate-50 p-2 text-left font-semibold">{name}</caption><thead><tr>{columns.map((c,i)=><th key={i} scope="col" className="border-b p-2">{c}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i} className="odd:bg-slate-50">{r.map((v,j)=><td key={j} className="border-b p-2 font-mono break-words">{show(v)}</td>)}</tr>)}</tbody></table>{!rows.length&&<p className="p-2 text-sm text-slate-600">No source rows supplied.</p>}</div>{typeof data.ddl==="string"&&<details><summary className="text-sm underline">Table definition</summary><pre className="overflow-auto whitespace-pre-wrap text-xs">{data.ddl}</pre></details>}</section>
}
const arrays:Record<string,string>={holes_kb:"Memory holes (KB)",requests_kb:"Allocation requests (KB)",references:"Page references",cylinder_range:"Cylinder range",requests:"Disk requests"};
export default function RevisionDatasetView({dataset}:{dataset:Data}){
 const tables=isRecord(dataset.tables)?Object.entries(dataset.tables).filter((pair):pair is [string,Data]=>isRecord(pair[1])):[];
 const sequence=Object.entries(arrays).filter(([key])=>Array.isArray(dataset[key])&&(dataset[key] as unknown[]).length<=80&&(dataset[key] as unknown[]).every(atom));
 return <details open className="space-y-3 rounded-lg border p-3"><summary className="font-semibold cursor-pointer">{typeof dataset.title==="string"?dataset.title:"Question dataset "+String(dataset.id??"")}</summary>
  {typeof dataset.description==="string"&&<p className="text-sm">{dataset.description}</p>}
  {typeof dataset.assumptions==="string"&&<p className="text-xs text-slate-600">{dataset.assumptions}</p>}
  {Array.isArray(dataset.columns)&&<Table name="Source data" data={dataset}/>}
  {tables.map(([name,data])=><Table key={name} name={name} data={data}/>)}
  {sequence.map(([key,label])=><div key={key}><h4 className="text-sm font-medium">{label}</h4><VisualState cells={(dataset[key] as unknown[]).map((v,i)=>({label:String(i+1),value:show(v)}))} layout="array" label={label}/></div>)}
  {atom(dataset.start)&&dataset.start!==undefined&&<p className="text-sm">Starting cylinder: {show(dataset.start)}</p>}
  {typeof dataset.initial_direction==="string"&&<p className="text-sm">Initial direction: {dataset.initial_direction}</p>}
  <details><summary className="cursor-pointer text-xs underline">Original source data</summary><pre className="overflow-auto text-xs">{JSON.stringify(dataset,null,2)}</pre></details>
 </details>;
}
