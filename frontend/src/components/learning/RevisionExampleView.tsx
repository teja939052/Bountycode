import VisualState from "./VisualState";
function exactArray(value:string){
 try{
  const array=JSON.parse(value);
  if(Array.isArray(array)&&array.length>0&&array.length<=24&&array.every(v=>v===null||["number","boolean","string"].includes(typeof v))&&array.every(v=>String(v).length<=180))
   return array.map((v,i)=>({label:String(i),value:v===null?"null":String(v)}));
 }catch{}
 return null;
}
export default function RevisionExampleView({example}:{example:Record<string,string>}){
 const input=example.input_display??example.input,output=example.output_display??example.output;
 if(typeof input!=="string"||typeof output!=="string")return <pre className="overflow-auto rounded-lg bg-slate-100 p-2 text-xs">{Object.entries(example).map(([k,v])=>k+": "+v).join("\n")}</pre>;
 return <section className="rounded-xl border p-3 space-y-2" aria-label="Source example">
  <h4 className="text-sm font-semibold">Example from source</h4>
  <div className="grid gap-3 sm:grid-cols-2">{[["Input",input],["Expected output",output]].map(([label,value])=>{
   const cells=exactArray(value);
   return <div key={label} className="min-w-0 rounded-lg bg-slate-50 p-2"><p className="text-xs font-semibold text-slate-700">{label}</p>{cells?<VisualState cells={cells} layout="array" label={label}/>:<pre className="whitespace-pre-wrap break-words text-sm">{value}</pre>}</div>;
  })}</div>
  {example.explanation&&<p className="text-sm whitespace-pre-wrap">{example.explanation}</p>}
 </section>;
}
