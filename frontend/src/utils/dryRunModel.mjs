// Immutable display-only dry-run tables for reviewed models and authored labs.
// No evaluation of arbitrary source, no simulated grading or complexity inference.
const layouts=new Set(["array","flow","relation","timeline","passage"]);
const plain=x=>!!x&&typeof x==="object"&&!Array.isArray(x);
const nonblank=(x,max)=>typeof x==="string"&&x.trim().length>0&&x.length<=max;
const cellsOk=cells=>Array.isArray(cells)&&cells.length>=1&&cells.length<=12&&cells.every(c=>plain(c)&&Object.keys(c).length===2&&nonblank(c.label,80)&&nonblank(c.value,180))&&new Set(cells.map(c=>c.label)).size===cells.length;
const clone=cells=>cells.map(({label,value})=>({label,value}));
export function reviewedRun(raw){
 if(!plain(raw)||raw.version!=="practice-walkthrough-v1"||raw.provenance!=="authored_model"||raw.execution_verified!==false||!nonblank(raw.title,120)||!Array.isArray(raw.frames)||raw.frames.length<2||raw.frames.length>80)return null;
 if(raw.frames.some(f=>!plain(f)||!layouts.has(f.layout)||!nonblank(f.caption,500)||!cellsOk(f.cells)||(f.source_line!==undefined&&(!Number.isSafeInteger(f.source_line)||f.source_line<1))))return null;
 const source=raw.source;
 if(source!==undefined&&(!plain(source)||Object.keys(source).length!==2||!["c","cpp","python","java"].includes(source.language)||
  !nonblank(source.code,20000)||source.code.split("\n").length>500||
  raw.frames.some(f=>!Number.isSafeInteger(f.source_line)||f.source_line<1||f.source_line>source.code.split("\n").length)))return null;
 const c=raw.complexity;
 if(c!==null&&(!plain(c)||Object.keys(c).length!==3||!["time","space","assumptions"].every(k=>nonblank(c[k],240))))return null;
 return {title:raw.title,scenarios:[{label:"Worked example",frames:raw.frames.map(f=>({caption:f.caption,layout:f.layout,cells:clone(f.cells),...(f.source_line===undefined?{}:{sourceLine:f.source_line})}))}],complexity:c?{...c}:null,...(source?{source:{language:source.language,code:source.code}}:{})};
}
export function labRuns(lab){
 if(!plain(lab)||lab.version!=="guided-trace-v1"||!nonblank(lab.title,120)||!Array.isArray(lab.scenarios)||lab.scenarios.length<1||lab.scenarios.length>4)return null;
 const scenarios=[];
 for(const s of lab.scenarios){
  if(!plain(s)||!nonblank(s.label,80)||!nonblank(s.setup,500)||!Array.isArray(s.steps)||s.steps.length<1||s.steps.length>8)return null;
  const frames=[];
  for(const [i,step] of s.steps.entries()){
   if(!plain(step)||!cellsOk(step.state)||!cellsOk(step.next_state)||!nonblank(step.explanation,600))return null;
   if(i===0)frames.push({caption:s.setup,layout:"relation",cells:clone(step.state)});
   else if(JSON.stringify(clone(step.state))!==JSON.stringify(frames.at(-1).cells))return null;
   frames.push({caption:step.explanation,layout:"relation",cells:clone(step.next_state)});
  }
  scenarios.push({label:s.label,frames});
 }
 if(new Set(scenarios.map(s=>s.label)).size!==scenarios.length)return null;
 return {title:lab.title,scenarios,complexity:null};
}
export function dryRunTable(frames){
 // A missing cell is a missing displayed value, not zero or proof of deletion.
 const columns=[...new Set(frames.flatMap(f=>f.cells.map(c=>c.label)))];
 return {columns,rows:frames.map((f,i)=>{const values=new Map(f.cells.map(c=>[c.label,c.value]));return {index:i,caption:f.caption,values:columns.map(c=>values.get(c)??null)};})};
}

function validGraphic(v){
 if(!plain(v))return false;
 const num=(x,lo,hi)=>typeof x==="number"&&Number.isFinite(x)&&x>=lo&&x<=hi;
 if(v.kind==="coordinates"&&Object.keys(v).length===4&&num(v.extent,1,1e9))return num(v.x,-v.extent,v.extent)&&num(v.y,-v.extent,v.extent);
 return v.kind==="clock"&&Object.keys(v).length===3&&num(v.hour,0,359.999999)&&num(v.minute,0,359.999999);
}
export function reviewedVisualRun(frames){
 if(!Array.isArray(frames)||frames.length<1||frames.length>80||frames.some(f=>!plain(f)||(Object.keys(f).length!==3+(f.visual!==undefined?1:0))||(f.visual!==undefined&&!validGraphic(f.visual))||!layouts.has(f.layout)||!nonblank(f.caption,500)||!cellsOk(f.cells)))return null;
 return {title:"Worked explanation",scenarios:[{label:"Explanation",frames:frames.map(f=>({caption:f.caption,layout:f.layout,cells:clone(f.cells),...(f.visual?{visual:{...f.visual}}:{})}))}],complexity:null};
}
