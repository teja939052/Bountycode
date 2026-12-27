import type {Demo,Frame,Prediction} from "./contracts";
export const SEARCH_VALUES=Object.freeze([2,5,8,12,16,23,38]);
export const SEARCH_CODE=Object.freeze([
 "def search(a, target):",
 "    low, high = 0, len(a) - 1",
 "    while low <= high:",
 "        mid = (low + high) // 2",
 "        if a[mid] == target:",
 "            return mid",
 "        if a[mid] < target:",
 "            low = mid + 1",
 "        else:",
 "            high = mid - 1",
 "    return -1",
]);
/** Fixed sorted input, variable target. Each revealed operation corresponds to an actual Python source line. */
export function binarySearchTrace(target:number):Frame[]{
 let low=0,high=SEARCH_VALUES.length-1,mid:number|null=null,found:number|null=null;
 const frames:Frame[]=[];
 function frame(line:number,title:string,narration:string,prediction?:Prediction,output?:string){
  const cells=[...SEARCH_VALUES.map((v,i)=>({label:"["+i+"]",value:String(v)})),{label:"low",value:String(low)},{label:"mid",value:mid===null?"—":String(mid)},{label:"high",value:String(high)},{label:"target",value:String(target)}];
  const activeIds=found===null?SEARCH_VALUES.flatMap((_,i)=>i>=low&&i<=high?["["+i+"]"]:[]):["["+found+"]"];
  const eliminatedIds=SEARCH_VALUES.flatMap((_,i)=>(found!==null?i!==found:i<low||i>high)?["["+i+"]"]:[]);
  frames.push({title,narration,cells,prediction,output,focus:{activeIds,eliminatedIds},codeState:{activeLine:line,badges:{low:String(low),mid:mid===null?"—":String(mid),high:String(high),target:String(target)}}});
 }
 const question=(prompt:string,correct:string,choices:string[],why:string,misconception:string,target:string,operation:Prediction["operation"],visualTargets?:Prediction["visualTargets"]):Prediction=>({prompt,correct,choices:[...new Set(choices)],why,misconception,target,operation,visualTargets});
 frame(2,"Set the search bounds","The array is sorted. Start at the first and last valid indices.");
 while(low<=high){
  mid=Math.floor((low+high)/2);const m=mid;
  const choices=Array.from(new Set([String(low),String(m),String(high),String(m+1)]));
  frame(4,"Calculate the middle index","Read low and high, then take the whole-number midpoint.",question("Which index is the midpoint?",String(m),choices,"("+low+" + "+high+") // 2 = "+m+".","mid is an index, not the value stored at that index.","mid","calculate",choices.filter(x=>Number(x)<SEARCH_VALUES.length).map(x=>({kind:"cell",target:"["+x+"]",choice:x}))));
  const value=SEARCH_VALUES[m];
  if(value===target){
   found=m;
   frame(6,"Return the matching index","The target equals the middle value.",question("What should search return?",String(m),[String(m),String(value),"-1"],"The value matches; return its index "+m+".","Return the index, not the value itself.","mid","stop"),String(m));return frames;
  }
  if(value<target){
   low=m+1;
   frame(8,"Move low past mid","Everything through the middle is too small.",question("Which side can still contain the target?","right",["left","right","both"],value+" is smaller than "+target+". Keep indices "+low+" through "+high+".","Because the array is sorted, every index at or left of mid is too small.","low","branch"));
  }else{
   high=m-1;
   frame(10,"Move high before mid","Everything from the middle onward is too large.",question("Which side can still contain the target?","left",["left","right","both"],value+" is greater than "+target+". Keep indices "+low+" through "+high+".","Because the array is sorted, every index at or right of mid is too large.","high","branch"));
  }
 }
 frame(11,"Return not found","The remaining search interval is empty.",question("What should search return now?","-1",["-1","0",String(mid)],"low is greater than high. There is no remaining candidate.","Do not return the last middle index unless it actually matched.","target","stop"),"-1");
 return frames;
}
export const binarySearchQuiz:Demo={id:"quiz-binary-search-showcase",title:"Find a target without checking every number",purpose:"Use sorted order to eliminate impossible indices.",trap:"Discard mid only after comparing its value. Stop when low exceeds high.",shortcut:"Compare, eliminate, repeat.",controls:[{key:"target",label:"Target",min:0,max:40,initial:23}],trace:({target})=>binarySearchTrace(target),quizScene:"binary-search",sourceCode:{language:"Python",lines:SEARCH_CODE}};
