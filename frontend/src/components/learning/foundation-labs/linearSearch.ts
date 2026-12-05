import type {Demo,Frame} from "./contracts";

const VALUES=[12,4,9,7,3,7];
export const linearSearch:Demo={
 id:"linear-search",title:"Find the missing signal",
 purpose:"Arrays store information, loops visit it and conditions decide whether it matches. Combine them to find a parcel by its label or a product by its ID in a small unsorted collection. We return the position, not the value. Unlike binary search, this needs no sorted order.",
 controls:[{key:"length",label:"Number of parcels",min:0,max:6,initial:6},{key:"target",label:"Target label",min:0,max:15,initial:7},{key:"first",label:"First parcel value",min:0,max:15,initial:12}],
 trace:({length,target,first})=>{
  const a=[first,...VALUES.slice(1)].slice(0,length), frames:Frame[]=[];
  const cells=(index:number,match=false)=>a.map((v,i)=>({label:"index "+i,value:String(v),active:i===index,status:i===index?(match?"match":"active"):i<index?"checked":"idle"} as const));
  frames.push({title:"Connect the dots",narration:"We know the value to find, but not its position. Start at index zero, check equality, and move forward only after a mismatch.",cells:cells(-1)});
  for(let i=0;i<a.length;i++){
   const match=a[i]===target;
   frames.push({title:"Comparison "+(i+1),narration:match?`Index ${i} contains ${target}. Return ${i} now; later duplicates do not matter.`:`${a[i]} is not ${target}. The data is unsorted, so this mismatch tells us nothing about later parcels. Move to the next index.`,cells:cells(i,match),...(match?{output:String(i)}:{})});
   if(match)return frames;
  }
  frames.push({title:"No match",narration:`All ${a.length} elements have been checked. Return -1 to represent absence.`,cells:cells(a.length),output:"-1"});
  return frames;
 },
 code:({length,target,first},l)=>{
  const a=[first,...VALUES.slice(1)].slice(0,length);
  if(l==="python")return `a = [${a.join(", ")}]\ntarget = ${target}\nresult = -1\nfor i in range(len(a)):\n    if a[i] == target:\n        result = i\n        break\nprint(result)`;
  const decl=l==="java"?`int[] a = {${a.join(", ")}};`:l==="cpp"?`std::vector<int> a = {${a.join(", ")}};`:`int a[] = {${a.length?a.join(", "):"0"}}; /* n is the logical length */`;
  return `${decl}\nint n = ${a.length}, target = ${target}, result = -1;\nfor (int i = 0; i < n; i++) {\n    if (a[i] == target) { result = i; break; }\n}\n${l==="c"?'printf("%d", result);':l==="cpp"?"std::cout << result;":"System.out.println(result);"}`;
 },
 shortcut:"The invariant: every index before i has been checked and does not match. Stop at the first match; only report absence after exhaustion. Best case O(1) for nonempty input; worst case O(n); extra space O(1).",
 trap:"Do not return -1 on the first mismatch, skip the last index, or return the matching value instead of its index. Empty input has zero comparisons."
};
