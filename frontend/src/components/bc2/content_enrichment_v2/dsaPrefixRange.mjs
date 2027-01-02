// Source-bound authored simulations. Bounded arithmetic is exact in JS safe
// integers; no claim about observed traces, VM storage or benchmark timings.
const MAX=32;
export const boundedPrefixInteger=(raw,min,max,label)=>{
 const text=String(raw??"").trim(),value=Number(text);
 if(!/^[+-]?\d+$/.test(text)||!Number.isSafeInteger(value)||value<min||value>max)throw Error(`${label}: enter a whole number from ${min} to ${max}.`);
 return value;
};
export function parsePrefixValues(rawValue) {
 const raw=String(rawValue??"").trim(),parts=raw?raw.split(","):[];
 if(parts.length>MAX)throw Error("Use at most 32 values.");
 return parts.map(value=>boundedPrefixInteger(value,-10000,10000,"Value"));
}
export function parsePrefixRanges(rawRanges,n,allowEmpty=true) {
 const queryText=String(rawRanges??"").trim(),parts=queryText.split(",");
 if(!queryText||parts.length>8)throw Error("Enter 1–8 ranges as left:right.");
 return parts.map(part=>{
  const split=part.split(":");if(split.length!==2)throw Error("Use left:right for each half-open range.");
  const l=boundedPrefixInteger(split[0],0,allowEmpty?n:n-1,"Left boundary");
  const r=boundedPrefixInteger(split[1],allowEmpty?l:l+1,n,"Right boundary");
  return [l,r];
 });
}
function inputs(input) {
 const a=parsePrefixValues(input.values);
 return {a,queries:parsePrefixRanges(input.ranges,a.length)};
}
function prefixRange(input,weighted){
 const {a,queries}=inputs(input),n=a.length;
 const start=weighted?boundedPrefixInteger(input.start,0,1,"Start weight"):0;
 const p=[0],w=weighted?[0]:null,frames=[],result=[],directResults=[];
 let buildOps=0,queryOps=0,directOps=0;
 const source=[
  "a = ["+a.join(", ")+"]",
  "queries = ["+queries.map(([l,r])=>`(${l}, ${r})`).join(", ")+"]",
  ...(weighted?[
   "start = "+start,
   "p = [0]; w = [0]",
   "for i, x in enumerate(a):",
   "    p.append(p[-1] + x); w.append(w[-1] + (i + 1) * x)",
   "for l, r in queries:",
   "    print(w[r] - w[l] - (l + 1 - start) * (p[r] - p[l]))",
  ]:[
   "p = [0]",
   "for x in a:",
   "    p.append(p[-1] ^ (x & 1))",
   "for l, r in queries:",
   "    print(p[r] ^ p[l])",
  ]),
 ].join("\n")+"\n";
 const buildLine=weighted?6:5,queryLine=weighted?8:7;
 const units=weighted?"Value additions, subtractions and multiplications (index arithmetic excluded)":"Parity XOR operations (normalizing a bit excluded)";
 function snapshot(title,detail,stage,{line,active=[],bounds=[],visual}={}){
  frames.push({title,detail,stage,...(line?{source_line:line}:{}),
   cells:a.map((value,index)=>({label:String(index),value:String(value),active:active.includes(index)})),
   headers:weighted?["Prefix boundary","Sum P","Global weighted sum W"]:["Prefix boundary","Parity P"],
   rows:p.map((value,k)=>[bounds.includes(k)?`→ ${k}`:String(k),value,...(weighted?[w[k]]:[])]),
   ...(visual?{visual}:{}),
  });
 }
 snapshot("Initialize boundary 0","The empty prefix is the identity. Prefix boundary k covers the first k elements, so the table has n+1 entries.","Build prefix tables",{line:weighted?4:3});
 for(let i=0;i<n;i++){
  if(weighted){p.push(p.at(-1)+a[i]);w.push(w.at(-1)+(i+1)*a[i]);buildOps+=3;}
  else{const bit=((a[i]%2)+2)%2;p.push(p.at(-1)^bit);buildOps++;}
  snapshot(`Include element ${i}`,weighted?`P[${i+1}] = ${p[i+1]}; W[${i+1}] = ${w[i+1]}. The global weight here is ${i+1}.`:`Normalize ${a[i]} to bit ${((a[i]%2)+2)%2}, then XOR with the prior parity. P[${i+1}] = ${p[i+1]}.`,"Build prefix tables",{line:buildLine,active:[i],bounds:[i+1]});
 }
 for(const [k,[l,r]] of queries.entries()){
  const active=Array.from({length:r-l},(_,offset)=>l+offset);
  let direct=0;
  for(const i of active){
   if(weighted){direct+=(i-l+start)*a[i];directOps+=2;}
   else{direct^=((a[i]%2)+2)%2;directOps++;}
   snapshot(`Query ${k+1}: scan index ${i}`,weighted?`Local weight ${i-l+start}; accumulated weighted sum ${direct}.`:`Accumulate parity of the range so far: ${direct}.`,"Compare: direct scan (not a source-line trace)",{active:[i],bounds:[l,r]});
  }
  const answer=weighted?w[r]-w[l]-(l+1-start)*(p[r]-p[l]):p[r]^p[l];
  queryOps+=weighted?4:1;
  result.push(answer);directResults.push(direct);
  snapshot(`Query ${k+1}: combine boundaries [${l}, ${r})`,weighted?`W[${r}] − W[${l}] = ${w[r]-w[l]}; P[${r}] − P[${l}] = ${p[r]-p[l]}. Adjust global weights by subtracting ${l+1-start} × the ordinary range sum. Answer ${answer}; direct scan ${direct}.`:`XOR cancels the common prefix: ${p[r]} XOR ${p[l]} = ${answer}; direct scan ${direct}.`,r===l?"Empty range: identity":"Query from two boundaries",{line:queryLine,active,bounds:[l,r]});
 }
 frames.push({title:"Compare equivalent results and work",detail:`Both methods return [${result.join(", ")}]. Counted ${units.toLowerCase()}. Direct scan is O(range length) per query, O(1) auxiliary algorithm storage. Prefix preparation is O(n) time and O(n) storage; each query is O(1). Building the tables may cost more for a single short query. Visualization snapshots and output storage are excluded.`,cells:[],headers:["Method","Preparation","Queries","Total"],rows:[["Scan",0,directOps,directOps],["Prefix",buildOps,queryOps,buildOps+queryOps]],stage:"Modeled operation counts, not timings"});
 const q=queries.length,series=weighted?[
  {name:"Direct, full ranges",formula:`2 × ${q} × n`,evaluate:x=>2*q*x},
  {name:"Two prefix tables",formula:`3n + 4 × ${q}`,evaluate:x=>3*x+4*q},
 ]:[
  {name:"Direct, full ranges",formula:`${q} × n`,evaluate:x=>q*x},
  {name:"Parity table",formula:`n + ${q}`,evaluate:x=>x+q},
 ];
 frames.push({title:"Scale full-range queries",detail:"Analytical comparison for the same number of full-range queries as the edited input. This is a mathematical growth model, not empirical latency and not the count for the actual edited ranges.",cells:[],visual:{kind:"analytical_growth",label:"Analytical work for full-range queries",unit:weighted?"Value arithmetic operations":"XOR operations",focus:n,series:series.map(({name,formula,evaluate})=>({name,formula,points:Array.from({length:MAX+1},(_,n)=>({n,value:evaluate(n)}))}))}});
 return {source,frames,result,directResults,prefix:p,weightedPrefix:w,operationCounts:{build:buildOps,queries:queryOps,direct:directOps},provenance:"authored-conceptual"};
}
export const prefixParityQueries=input=>prefixRange(input,false);
export const weightedPrefixQueries=input=>prefixRange(input,true);
