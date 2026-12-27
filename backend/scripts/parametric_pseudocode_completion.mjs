// Original, unverified pseudocode practice candidates; not assessment material.
export function registerPseudoCompletion(add) {
 const fmt=a=>a.join(", ");
 add("pseudo-reverse-digits","pseudocode.state_tracing","timeline",i=>{
  const original=123+11*i;let value=original,reversed=0,steps=0;
  while(value>0){reversed=reversed*10+value%10;value=Math.floor(value/10);steps++;}
  const check=Number([...String(original)].reverse().join(""));
  return [`Pseudocode: n←${original}, rev←0. WHILE n>0: rev←rev*10+(n MOD 10); n←FLOOR(n/10). PRINT rev. What is printed?`,reversed,check,"Take the last decimal digit, append it to rev, then remove it from n.","Every iteration extracts the units digit and builds the reversed integer.",{Input:original,Rule:"rev=rev×10+n%10"},{Reversed:reversed,Iterations:steps},[original,steps,reversed+10]];
 });
 add("pseudo-sentinel-stop-sum","pseudocode.boundary_termination","timeline",i=>{
  const nums=[i+2,3+i%4,7+i,i+5,i+8],p=i%5,a=[...nums.slice(0,p),-1,...nums.slice(p)];let s=0;
  for(const v of a){if(v===-1)break;s+=v;}
  const check=nums.slice(0,p).reduce((x,y)=>x+y,0);
  return [`Pseudocode: sum←0. FOR each x in [${fmt(a)}] from left to right: IF x=-1 THEN BREAK; sum←sum+x. PRINT sum. Output?`,s,check,"The sentinel -1 stops processing immediately; later elements are never added.","Only values strictly before the first sentinel contribute to sum.",{Values:fmt(a),Sentinel:-1},{Processed:p,Sum:s},[nums.reduce((x,y)=>x+y,0),s+nums[p],-1]];
 });
 add("pseudo-prefix-running-total","pseudocode.accumulator_patterns","array",i=>{
  const arr=[i+1,2+i%5,5+i,3+i%4,i+2,6+i%3],target=1+i%4;
  const prefixes=[];let running=0;for(const x of arr){running+=x;prefixes.push(running);}
  const answer=prefixes[target],check=arr.slice(0,target+1).reduce((x,y)=>x+y,0);
  return [`Pseudocode: running←0; FOR j from 0 through 5: running←running+a[j]; prefix[j]←running. Array a=[${fmt(arr)}]. What is prefix[${target}]?`,answer,check,"The entry at index j contains the sum of a[0] through a[j], inclusive.","Update the running total before saving each prefix entry.",{Array:fmt(arr),Index:target},{Prefixes:fmt(prefixes),Answer:answer},[arr[target],running,answer+arr[target+1]]];
 });
 add("pseudo-binary-shift-count","pseudocode.boundary_termination","timeline",i=>{
  const n=7+13*i;let x=n,count=0;
  while(x>0){x=Math.floor(x/2);count++;}
  const check=n.toString(2).length;
  return [`Pseudocode: x←${n}; count←0. WHILE x>0: x←FLOOR(x/2); count←count+1. PRINT count. Output?`,count,check,"Halving a positive integer until zero counts how many binary digits it has.","Each floor division by two removes one binary digit; the loop ends at zero.",{Start:n,Operation:"floor(x/2)"},{Iterations:count,"Binary form":n.toString(2)},[n,Math.floor(n/2),count+1]];
 });
 add("pseudo-euclid-remainder-iterations","pseudocode.dry_run_techniques","timeline",i=>{
  const a=54+7*i,b=20+i;let count=0,x=a,y=b;
  while(y!==0){[x,y]=[y,x%y];count++;}
  const recursive=(p,q)=>q===0?0:1+recursive(q,p%q);
  const check=recursive(a,b);
  return [`Pseudocode: a←${a}; b←${b}; steps←0. WHILE b≠0: temp←a MOD b; a←b; b←temp; steps←steps+1. PRINT steps. Output?`,count,check,"Count each remainder calculation, including the one that produces zero.","The Euclidean loop updates the pair (a,b) to (b,a mod b) until b becomes zero.",{"Initial a":a,"Initial b":b},{"Final gcd":x,Steps:count},[x,a+b,count+1]];
 });
 add("pseudo-mirror-comparison-count","pseudocode.algorithm_correctness","array",i=>{
  const a=[i+1,i+2,i+3,i+4,i+3,i+2,i+1],mode=i%4;
  if(mode===0)a[6]+=1;else if(mode===1)a[5]+=1;else if(mode===2)a[4]+=1;
  let l=0,r=a.length-1,count=0;while(l<r&&a[l]===a[r]){count++;l++;r--;}
  const reference=[0,1,2].findIndex(k=>a[k]!==a[6-k]);
  const expected=reference===-1?3:reference;
  return [`Pseudocode: left←0, right←6, matches←0. WHILE left<right AND a[left]=a[right]: matches++; left++; right--; PRINT matches. Given a=[${fmt(a)}], what prints?`,count,expected,"Compare mirrored ends; stop at the first mismatch.","Count only successful left/right comparisons; the central cell is never compared with itself.",{Array:fmt(a)},{Matches:count,"Next left":l,"Next right":r},[a.length,count+1,6]];
 });
 add("pseudo-grid-alternating-cells","pseudocode.nested_loops","relation",i=>{
  const rows=2+i%5,cols=3+i,count=Array.from({length:rows},(_,r)=>Array.from({length:cols},(_,c)=>Number((r+c)%2===0)).reduce((a,b)=>a+b,0)).reduce((a,b)=>a+b,0);
  const check=Math.ceil(rows*cols/2);
  return [`Pseudocode: count←0. FOR r from 0 to ${rows-1} inclusive: FOR c from 0 to ${cols-1} inclusive: IF (r+c) MOD 2 = 0 THEN count++. PRINT count. Output?`,count,check,"Every other grid square qualifies, starting at (0,0).","Even row+column positions form one color of a checkerboard; count that color.",{Rows:rows,Columns:cols,Rule:"(r+c)%2==0"},{Qualifying:count,Cells:rows*cols},[rows*cols,Math.floor(rows*cols/2)+1,count+1]];
 });
}
