// Literal source presentation, not a solver, grading key or inferred execution.
export function sourceSegments(text){
 if(typeof text!=="string"||!text.trim())return [];
 const segments=typeof Intl.Segmenter==="function"
  ?Array.from(new Intl.Segmenter("en",{granularity:"sentence"}).segment(text),s=>s.segment)
  :text.split(/(?<=\n)/);
 const nonempty=[];
 for(const part of segments){
  if(!part.trim()&&nonempty.length)nonempty[nonempty.length-1]+=part;
  else nonempty.push(part);
 }
 return nonempty.length>80?[...nonempty.slice(0,79),nonempty.slice(79).join("")]:nonempty;
}

// Extract only explicitly authored numeric lists, arithmetic equalities and
// arrow notation. Preserve verbatim values and the exact matched fragment.
// Never calculate values, infer dependencies or assign an algorithm.
export function sourceVisuals(text){
 if(typeof text!=="string"||text.length>12000)return [];
 const result=[],seen=new Set();
 const add=(kind,fragment,values)=>{
  if(result.length>=6||seen.has(fragment)||values.length<2||values.length>12||
     values.some(v=>!v.trim()||v.length>180))return;
  seen.add(fragment);
  result.push({kind,fragment,cells:values.map((value,i)=>({label:String(i+1),value}))});
 };
 // Bracketed lists may omit whitespace; ordinary lists require whitespace
 // after commas so thousands separators are never treated as array cells.
 const num="[-+]?\\d+(?:\\.\\d+)?";
 const bracket=new RegExp("\\[\\s*"+num+"(?:\\s*,\\s*"+num+")+\\s*\\]","g");
 for(const match of text.matchAll(bracket)){
  add("list",match[0],match[0].slice(1,-1).split(",").map(v=>v.trim()));
 }
 const series=new RegExp("(?<![\\w.,])"+num+"(?:, +"+num+")+(?![\\w,]|\\.\\d)","g");
 for(const match of text.matchAll(series)){
  if(!result.some(v=>v.fragment.includes(match[0])))add("list",match[0],match[0].split(",").map(v=>v.trim()));
 }
 // Only literal numeric arithmetic, with an equals sign already in source.
 // Exclude code comparisons, variable assignments and ambiguous operator runs.
 const expr=num+"(?: *[+×*÷/−-] *"+num+"){0,8}";
 const equality=new RegExp("(?<![\\w.,<>!=+*/−-])"+expr+"(?: *=(?!=) *"+expr+"){1,5}(?![\\w,<>!=+*/−-]|\\.\\d)","g");
 for(const match of text.matchAll(equality)){
  if(/[+×*÷/−-]/.test(match[0]))add("equality",match[0],match[0].split("=").map(v=>v.trim()));
 }
 for(const line of text.split(/\n/)){
  const parts=line.split("→").map(v=>v.trim());
  if(parts.length>=2&&parts.length<=12&&line.length<=500)add("arrow",line,parts);
  // Display author-delimited prose clauses side by side, never as an
  // inferred causal chain. Avoid source-code statements and SQL fragments.
  if(!/[{}<>]/.test(line)&&line.length<=500){
   const clauses=line.split(";").map(v=>v.trim()).filter(Boolean);
   if(clauses.length>=2&&clauses.length<=6&&clauses.every(v=>v.length<=180&&/[A-Za-z]{2,} +[A-Za-z]{2,}/.test(v)&&!/[()=]/.test(v)))
    add("clauses",line,clauses);
  }
 }
 return result;
}

// Resolve a displayed option only by explicit authored key or one exact
// source answer text. Never infer indices, fuzzy-match, or grade the learner.
export function sourceChoice(options,answerKey,answerText){
 if(!Array.isArray(options)||options.length<2||options.length>20||
    options.some(o=>!o||typeof o.id!=="string"||typeof o.text!=="string")||
    new Set(options.map(o=>o.id)).size!==options.length)return null;
 if(typeof answerKey==="string"&&answerKey.trim()){
  const match=options.find(o=>o.id===answerKey);
  return match?{id:match.id,basis:"source_key"}:null;
 }
 const matches=options.filter(o=>o.text===answerText&&typeof answerText==="string"&&answerText.trim());
 return matches.length===1?{id:matches[0].id,basis:"exact_source_text"}:null;
}
