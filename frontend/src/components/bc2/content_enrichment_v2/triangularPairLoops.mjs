// Source-bound authored teaching model for kinetic.beginner.loops.19.v1.
// Enumerates visits, not a runtime trace or evidence of independent mastery.
export function triangularPairLoops(input) {
 const raw=String(input.n??"").trim(),mode=String(input.mode);
 if(!/^\d{1,2}$/.test(raw)||Number(raw)>12)throw Error("Enter a whole number of positions from 0 to 12.");
 const n=Number(raw);
 if(!["distinct","ordered","all"].includes(mode))throw Error("Choose distinct, ordered or all.");
 const ordered=mode==="ordered",distinct=mode==="distinct";
 const lines=[
  "n = "+n,
  "total = 0; first = last = None",
  "for i in range(n):",
  distinct?"    for j in range(i + 1, n):":"    for j in range(n):",
  ...(ordered?["        if i == j: continue"]:[]),
  "        total += 1",
  "        if first is None: first = (i, j)",
  "        last = (i, j)",
  "print(total, first, last)",
 ];
 const updateLine=ordered?6:5,endLine=lines.length;
 const source=lines.join("\n")+"\n";
 const frames=[],pairs=[],rowCounts=Array(n).fill(0);
 const boardRows=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>`${i},${j}`));
 let candidates=0;
 const label=pair=>pair?`(${pair[0]}, ${pair[1]})`:"none";
 function add(title,detail,line,i=null,j=null) {
  frames.push({
   title,detail,source_line:line,
   cells:[
    {label:"outer i",value:i===null?"—":String(i)},
    {label:"inner j",value:j===null?"—":String(j)},
    {label:"inner visits this row",value:i===null?"—":String(rowCounts[i])},
    {label:"total pair visits",value:String(pairs.length)},
    {label:"candidate iterations",value:String(candidates)},
    {label:"first pair",value:label(pairs[0])},
    {label:"last pair",value:label(pairs.at(-1))},
   ],
   headers:["Outer i","Visits so far"],rows:rowCounts.map((count,index)=>[index,count]),
   ...(n?{board:{rows:boardRows,selected:pairs.map(pair=>[...pair]),...(j!==null?{active:[i,j]}:{})}}:{}),
  });
 }
 add("Before the loops","Predict the number of visits. The grid records index pairs, not values or observed memory.",2);
 for(let i=0;i<n;i++) {
  const start=distinct?i+1:0;
  add("Set the inner lower bound",`For i = ${i}, j starts at ${start}; the exclusive stop is ${n}.`,4,i);
  for(let j=start;j<n;j++){
   candidates++;
   if(ordered&&i===j){
    add("Skip self-pair","The inner loop still iterates here, but i == j does not count as a pair visit.",5,i,j);
    continue;
   }
   pairs.push([i,j]);rowCounts[i]++;
   add("Visit pair "+label([i,j]),distinct?"The invariant i < j excludes self-pairs and prevents reverse duplicates.":"Visit this ordered coordinate; reversing the indices is a different coordinate.",updateLine+2,i,j);
  }
  add("Finish outer row",`Row ${i} visits ${rowCounts[i]} pair(s). ${distinct&&i===n-1?"The final row has no eligible inner iterations.":""}`,4,i);
 }
 const formula=distinct?"n(n−1)/2":ordered?"n(n−1)":"n²";
 add("Count and compare",`Summing the row counts gives ${pairs.length} = ${formula} at n=${n}. First: ${label(pairs[0])}; last: ${label(pairs.at(-1))}. The enumeration is Θ(n²) time as n grows and O(1) auxiliary algorithm storage for the shown counting code, excluding visualization snapshots. Counting alone uses the closed form in O(1) arithmetic operations under bounded integer arithmetic; it does not enumerate pairs.`,endLine);
 return {source,frames,result:pairs.length,pairs,rowCounts,candidateIterations:candidates,first:pairs[0]??null,last:pairs.at(-1)??null,provenance:"authored-conceptual"};
}
