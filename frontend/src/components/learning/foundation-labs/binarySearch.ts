import type {Demo,Frame} from "./contracts";

const VALUES=[3,7,12,18,24,31,39,46];
function prefixLength(size:number|undefined){
 return typeof size==="number"&&Number.isFinite(size)?Math.min(VALUES.length,Math.max(0,Math.trunc(size))):VALUES.length;
}

export const binarySearch:Demo={
 id:"binary-search",
 title:"Eliminate half of a sorted interval",
 purpose:"Search the selected prefix of a sorted array. Each comparison keeps only the half that might contain the target; an empty range needs no comparisons.",
 controls:[
  {key:"target",label:"Target",min:0,max:50,initial:31},
  {key:"size",label:"Sorted prefix length",min:0,max:VALUES.length,initial:VALUES.length},
 ],
 trace:({target,size})=>{
  const n=prefixLength(size),values=VALUES.slice(0,n);
  let lo=0,hi=n-1;
  const frames:Frame[]=[];
  if(!n)frames.push({title:"Empty search range",narration:"The selected prefix is empty, so no comparisons are needed.",cells:[]});
  while(lo<=hi){
   const mid=lo+Math.floor((hi-lo)/2),value=values[mid];
   frames.push({
    title:`Compare at index ${mid}`,
    narration:`${value} ${value===target?"equals":value<target?"is smaller than":"is larger than"} ${target}. ${value===target?"Found it.":value<target?"Discard the left part including mid.":"Discard the right part including mid."}`,
    cells:values.map((v,i)=>({label:String(i),value:i<lo||i>hi?"x":String(v),active:i===mid})),
   });
   if(value===target){
    frames.push({title:"Found",narration:`Return index ${mid}.`,cells:[{label:"index",value:String(mid),active:true}],output:String(mid)});
    return frames;
   }
   if(value<target)lo=mid+1;else hi=mid-1;
  }
  return [...frames,{title:"Not found",narration:"The interval is empty. Return -1.",cells:[{label:"index",value:"-1",active:true}],output:"-1"}];
 },
 code:({target,size},language)=>{
  const n=prefixLength(size);
  return language==="python"
   ?`a=[3,7,12,18,24,31,39,46]\ntarget=${target}\nn=${n} # search the first n sorted values\nlo,hi=0,n-1\nresult=-1\nwhile lo<=hi:\n    mid=lo+(hi-lo)//2\n    if a[mid]==target:\n        result=mid\n        break\n    if a[mid]<target: lo=mid+1\n    else: hi=mid-1\nprint(result)`
   :`${language==="java"?"int[] a":"int a[]"}={3,7,12,18,24,31,39,46};\nint target=${target},n=${n},lo=0,hi=n-1,result=-1;\nwhile(lo<=hi){\n int mid=lo+(hi-lo)/2;\n if(a[mid]==target){result=mid;break;}\n if(a[mid]<target)lo=mid+1;\n else hi=mid-1;\n}\n${language==="c"?'printf("%d",result);':language==="cpp"?"std::cout << result;":"System.out.println(result);"}`;
 },
 shortcut:"Maintain the invariant that any possible target remains inside [lo, hi]. Each unsuccessful comparison shrinks that interval.",
 trap:"The selected prefix must be sorted. This implementation finds any matching index, not necessarily the first duplicate.",
};
