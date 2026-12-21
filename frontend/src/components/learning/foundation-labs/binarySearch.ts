import type {Demo,Frame} from "./contracts";
const A=[3,7,12,18,24,31,39,46];
export const binarySearch:Demo={
 id:"binary-search",title:"Eliminate half of a sorted interval",purpose:"Binary search uses sorted order to discard positions that cannot contain the target. Compare with the middle value; keep only the half that might still contain the target.",
 controls:[{key:"target",label:"Target",min:0,max:50,initial:31}],
 trace:({target})=>{let lo=0,hi=A.length-1;const f:Frame[]=[];while(lo<=hi){const mid=lo+Math.floor((hi-lo)/2);f.push({title:`Compare at index ${mid}`,narration:`${A[mid]} ${A[mid]===target?"equals":A[mid]<target?"is smaller than":"is larger than"} ${target}. ${A[mid]===target?"Found it.":A[mid]<target?"Discard the left part including mid.":"Discard the right part including mid."}`,cells:A.map((v,i)=>({label:String(i),value:i<lo||i>hi?"×":String(v),active:i===mid}))});if(A[mid]===target){f.push({title:"Found",narration:`Return index ${mid}.`,cells:[{label:"index",value:String(mid),active:true}],output:String(mid)});return f;}if(A[mid]<target)lo=mid+1;else hi=mid-1;}return [...f,{title:"Not found",narration:"The interval is empty. Return -1.",cells:[{label:"index",value:"-1",active:true}],output:"-1"}]},
 compare:({target})=>{
  const linear:Frame[]=[];
  for(let i=0;i<A.length;i++){
   const found=A[i]===target;
   linear.push({title:`Inspect index ${i}`,narration:found?`Found ${target} at index ${i}.`:`Index ${i} does not match ${target}.`,cells:A.map((v,j)=>({label:String(j),value:String(v),active:j===i,status:j===i?(found?"match":"active"):j<i?"checked":"idle"})),...(found?{output:String(i)}:i===A.length-1?{output:"-1"}:{})});
   if(found)break;
  }
  const binary=binarySearch.trace({target}).filter(frame=>frame.output===undefined);
  return {unit:"array positions inspected",assumption:"Same sorted array, exact-match search, one inspected position per comparison. These are authored operation counts, not runtime timings.",methods:[{name:"Linear search",cost:"O(n)",frames:linear},{name:"Binary search",cost:"O(log n)",frames:binary}]};
 },
 code:({target},l)=>l==="python"?`a=[3,7,12,18,24,31,39,46]\ntarget=${target}\nlo,hi=0,len(a)-1\nresult=-1\nwhile lo<=hi:\n    mid=lo+(hi-lo)//2\n    if a[mid]==target:\n        result=mid\n        break\n    if a[mid]<target: lo=mid+1\n    else: hi=mid-1\nprint(result)`:`${l==="java"?"int[] a":"int a[]"}={3,7,12,18,24,31,39,46};\nint target=${target},lo=0,hi=7,result=-1;\nwhile(lo<=hi){\n int mid=lo+(hi-lo)/2;\n if(a[mid]==target){result=mid;break;}\n if(a[mid]<target)lo=mid+1;\n else hi=mid-1;\n}\n${l==="c"?'printf("%d",result);':l==="cpp"?"std::cout << result;":"System.out.println(result);"}`,
 shortcut:"Maintain the invariant that any possible target remains inside [lo, hi]. Each unsuccessful comparison shrinks that interval.",trap:"The array must be sorted. This implementation finds any matching index, not necessarily the first duplicate."
};
