import type {Demo,Frame} from "./contracts";
export const bubbleSort:Demo={
 id:"bubble-sort",title:"Move parcels into order",
 purpose:"Searching a sorted collection can be faster. Sorting is the operation that creates that order. Compare neighboring parcels, swap only when the left value is larger, and watch the largest remaining value settle at the right boundary.",
 controls:[{key:"first",label:"First value",min:0,max:9,initial:8},{key:"second",label:"Second value",min:0,max:9,initial:3},{key:"length",label:"Collection size",min:0,max:6,initial:6}],
 trace:({first,second,length})=>{
  const a=[first,second,5,2,5,1].slice(0,length),f:Frame[]=[];
  const cells=(j=-2,end=a.length)=>a.map((v,i)=>({label:"index "+i,value:String(v),active:i===j||i===j+1,status:(i>=end?"checked":i===j||i===j+1?"active":"idle") as "checked"|"active"|"idle"}));
  f.push({title:"Start",narration:"An unsorted collection has no guaranteed ascending order. We will repeatedly compare neighbors.",cells:cells()});
  for(let end=a.length-1;end>0;end--){
   let swapped=false;
   for(let j=0;j<end;j++){
    const left=a[j],right=a[j+1];
    f.push({title:"Compare neighbors",narration:left>right?`${left} is greater than ${right}, so exchange these neighbors.`:`${left} is at most ${right}, so preserve their order.`,cells:cells(j,end+1)});
    if(left>right){[a[j],a[j+1]]=[right,left];swapped=true;f.push({title:"Swap",narration:"The larger value has moved one position to the right.",cells:cells(j,end+1)});}
   }
   f.push({title:"Boundary locked",narration:"The largest value in the remaining prefix is now at its final index.",cells:cells(-2,end)});
   if(!swapped)break;
  }
  f.push({title:"Sorted",narration:"No inversion remains. Each adjacent pair is in ascending order.",cells:cells(-2,0),output:"["+a.join(", ")+"]"});
  return f;
 },
 code:({first,second,length},l)=>{
  const a=[first,second,5,2,5,1].slice(0,length);
  if(l==="python")return `a = [${a.join(", ")}]\nfor end in range(len(a)-1, 0, -1):\n    swapped = False\n    for j in range(end):\n        if a[j] > a[j+1]:\n            a[j], a[j+1] = a[j+1], a[j]\n            swapped = True\n    if not swapped: break\nprint(a)`;
  const decl=l==="java"?`int[] a = {${a.join(", ")}};`:`int a[] = {${a.length?a.join(", "):"0"}};`;
  return `${decl}\nint n = ${a.length};\nfor (int end = n-1; end > 0; end--) {\n    int swapped = 0;\n    for (int j = 0; j < end; j++) {\n        if (a[j] > a[j+1]) {\n            int t = a[j]; a[j] = a[j+1]; a[j+1] = t;\n            swapped = 1;\n        }\n    }\n    if (swapped == 0) break;\n}\n${l==="java"?"System.out.println(java.util.Arrays.toString(a));":l==="cpp"?'std::cout << "["; for(int i=0;i<n;i++){if(i) std::cout << ", "; std::cout << a[i];} std::cout << "]";':'printf("["); for(int i=0;i<n;i++){if(i) printf(", "); printf("%d",a[i]);} printf("]");'}`;
 },
 shortcut:"After each full pass, the suffix is fixed. Early stopping gives O(n) best-case time; worst case O(n²), extra space O(1). Strict greater-than swaps preserve equal-key order.",
 trap:"The inner loop stops before end so j+1 is valid. Do not swap equal keys if stability matters."
};
