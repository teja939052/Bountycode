import type {Demo,Frame} from "./contracts";
export const hashing:Demo={
 id:"hashing",title:"Count without searching the entire history",
 purpose:"Linear search revisits values when we need their frequency. A frequency table records counts by key as data arrives. This supports duplicate detection and many placement array and string patterns. The bounded key domain here uses direct addressing to explain the idea before general hash maps.",
 controls:[{key:"first",label:"First key",min:0,max:4,initial:2},{key:"target",label:"Key to query",min:0,max:4,initial:2},{key:"length",label:"Input length",min:0,max:6,initial:6}],
 trace:({first,target,length})=>{
  const a=[first,1,2,4,1,2].slice(0,length), counts=[0,0,0,0,0],f:Frame[]=[];
  const cells=(key=-1)=>counts.map((v,i)=>({label:"key "+i,value:String(v),active:i===key}));
  f.push({title:"Initialize counts",narration:"One counter per possible key. Each starts at zero.",cells:cells()});
  for(const key of a){counts[key]++;f.push({title:"Visit key "+key,narration:"Increment only the counter for "+key+". The new count is "+counts[key]+".",cells:cells(key)});}
  return [...f,{title:"Query frequency",narration:"Read the counter at key "+target+". Absent keys have count zero.",cells:cells(target),output:String(counts[target])}];
 },
 code:({first,target,length},l)=>{
 const a=[first,1,2,4,1,2].slice(0,length);
 if(l==="python")return `a = [${a.join(", ")}]\ncounts = [0]*5\nfor key in a: counts[key] += 1\nprint(counts[${target}])`;
 const decl=l==="java"?`int[] a={${a.join(", ")}}, counts=new int[5];`:`int a[]={${a.length?a.join(", "):"0"}}, counts[5]={0};`;
 return `${decl}\nfor(int i=0;i<${a.length};i++) counts[a[i]]++;\n${l==="java"?`System.out.println(counts[${target}]);`:l==="cpp"?`std::cout << counts[${target}];`:`printf("%d",counts[${target}]);`}`;
 },
 shortcut:"For a small bounded key domain use a frequency array: O(n+K) initialization and counting, O(K) space, O(1) lookup. For arbitrary keys use a hash map with expected constant-time lookup under suitable hashing.",
 trap:"Direct indexing is not a general hash table. Arbitrary or negative keys need a mapping; hash collisions need resolution. Worst-case hash-map lookup is not always O(1)."
};
