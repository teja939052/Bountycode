import type {Demo,Frame} from "./contracts";
export const stackQueue:Demo={
 id:"stack-queue",title:"Choose which item leaves first",
 purpose:"Arrays hold values, but data structures also define how we access them. A stack models undo and function calls; a queue models tasks waiting to be processed. The same arrival sequence can produce different departure orders.",
 controls:[{key:"count",label:"Arriving items",min:0,max:5,initial:4},{key:"fifo",label:"Removal policy (0 = stack, 1 = queue)",min:0,max:1,initial:0}],
 trace:({count,fifo})=>{
  const a:number[]=[],out:number[]=[],f:Frame[]=[];
  const frame=(title:string,narration:string,active=-1):Frame=>({title,narration,cells:[...a.map((v,i)=>({label:(i===0?"front / bottom":i===a.length-1?"back / top":"slot "+i),value:String(v),active:i===active})),{label:"removed",value:out.join(", ")||"—"}]});
  f.push(frame("Choose the rule",fifo?"Queue: first in, first out.":"Stack: last in, first out."));
  for(let i=1;i<=count;i++){a.push(i);f.push(frame("Insert "+i,"Append the next arriving item at the back.",a.length-1));}
  while(a.length){const v=fifo?a.shift()!:a.pop()!;out.push(v);f.push(frame("Remove "+v,fifo?"Remove the oldest remaining item.":"Remove the most recently inserted item."));}
  return [...f,{...frame("Empty","All items have departed. Stop before another removal."),output:"["+out.join(", ")+"]"}];
 },
 code:({count,fifo},l)=>{
  if(l==="python")return `from collections import deque\na = deque(range(1, ${count}+1))\nout = []\nwhile a:\n    out.append(a.${fifo?"popleft":"pop"}())\nprint(out)`;
  if(l==="cpp")return `std::deque<int> a;\nfor(int i=1;i<=${count};i++) a.push_back(i);\nstd::cout << "[";\nwhile(!a.empty()){\n  std::cout << a.${fifo?"front":"back"}();\n  a.${fifo?"pop_front":"pop_back"}();\n  if(!a.empty()) std::cout << ", ";\n}\nstd::cout << "]";`;
  if(l==="java")return `java.util.Deque<Integer> a = new java.util.ArrayDeque<>();\nfor(int i=1;i<=${count};i++) a.addLast(i);\njava.util.List<Integer> out = new java.util.ArrayList<>();\nwhile(!a.isEmpty()) out.add(a.${fifo?"removeFirst":"removeLast"}());\nSystem.out.println(out);`;
  return `int a[5], head=0, tail=0;\nfor(int i=1;i<=${count};i++) a[tail++]=i;\nprintf("[");\nwhile(head<tail){\n    printf("%d",a[${fifo?"head++":"--tail"}]);\n    if(head<tail) printf(", ");\n}\nprintf("]");`;
 },
 shortcut:"LIFO reverses the arrival order; FIFO preserves it. A deque or appropriate indexed buffer supports constant-time endpoint operations.",
 trap:"Never pop or dequeue an empty structure. A naive array queue that shifts every element on removal costs O(n)."
};
