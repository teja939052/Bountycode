import type {Control,Demo,Frame} from "./contracts";
const c=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const f=(title:string,narration:string,cells:Frame["cells"],output?:string,layout:Frame["layout"]="array"):Frame=>({title,narration,cells,output,layout});
const control=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const lab=(id:string,title:string,purpose:string,controls:Control[],trace:Demo["trace"],shortcut:string,trap:string):Demo=>({id,title,purpose,controls,trace,shortcut,trap});
export const dsaStoryLabs:Demo[]=[
 lab("story-array-traversal","Running total","Visit every index exactly once.",[control("a","First value",-5,9,3),control("b","Second value",-5,9,1),control("d","Third value",-5,9,4),control("extra","Append 2 (0=no, 1=yes)",0,1,0)],({a,b,d,extra})=>{
 const arr=[a,b,d,...(extra?[2]:[])];let total=0;const cells=(pos:number)=>[...arr.map((v,i)=>c("Index "+i,v,i===pos)),c("Total",total)];
 const frames=[f("Initialize","Set total to zero.",cells(-1))];
 for(let i=0;i<arr.length;i++){total+=arr[i];frames.push(f("Visit "+i,"Add the current element once.",cells(i)));}
 return [...frames,f("Done","Every element was included.",cells(-1),String(total))];
 },"Maintain one running sum.","Do not start at index 1."),
 lab("story-prefix-range","Prefix boundaries","Build a prefix table and answer an inclusive range.",[control("left","Left index",0,3,1),control("right","Right index",0,3,2),control("middle","Value at index 2",-5,9,-1)],({left,right,middle})=>{
 const a=[2,5,middle,4],l=Math.min(left,right),r=Math.max(left,right),p=[0];const frames=[f("Initialize","P[0] is the sum of zero elements.",[c("P[0]",0)])];
 for(let i=0;i<a.length;i++){p.push(p[i]+a[i]);frames.push(f("Extend prefix","P["+(i+1)+"] = P["+i+"] + a["+i+"].",[...a.map((v,j)=>c("a["+j+"]",v,i===j)),...p.map((v,j)=>c("P["+j+"]",v,j===i+1))]));}
 return [...frames,f("Query","Use the ordered endpoints "+l+".."+r+" and subtract P[l] from P[r+1].",[...p.map((v,j)=>c("P["+j+"]",v,j===l||j===r+1)),c("Sum",p[r+1]-p[l],true)],String(p[r+1]-p[l]))];
 },"Use P[r+1] - P[l].","Do not confuse element indices with prefix boundaries."),
 lab("story-hash-frequency","Count repeated keys","Increment one map entry for each occurrence.",[control("target","Target key",1,5,4),control("extra","Append 4 (0=no, 1=yes)",0,1,0)],({target,extra})=>{
 const a=[4,1,4,2,4,...(extra?[4]:[])],m=new Map<number,number>();const frames=[f("Empty map","No values have been visited.",a.map((v,i)=>c("Index "+i,v)))];
 for(let i=0;i<a.length;i++){const v=a[i];m.set(v,(m.get(v)||0)+1);frames.push(f("Visit "+i,"Increment the counter for key "+v+".",[...a.map((x,j)=>c("Index "+j,x,j===i)),...Array.from(m).map(([k,n])=>c("Key "+k,n,k===v))],undefined,"relation"));}
 return [...frames,f("Lookup","Read the counter, or zero for an absent key.",[c("Target",target),c("Frequency",m.get(target)||0,true)],String(m.get(target)||0),"relation")];
 },"Increment rather than overwrite.","Repeated keys share one entry."),
 lab("story-factorial","Call and return","Trace the base case and the multiplication during unwinding.",[control("n","Nonnegative n",0,7,4)],({n})=>{
 const frames:Frame[]=[];const stack:number[]=[];for(let k=n;k>=0;k--){stack.push(k);frames.push(f("Call fact("+k+")",k?"Save n and call the smaller problem.":"The base returns 1.",stack.map((v,i)=>c("Frame "+i,"fact("+v+")",i===stack.length-1)),undefined,"timeline"));}
 let result=1;for(let k=0;k<=n;k++){if(k)result*=k;stack.pop();frames.push(f("Return from "+k,"Return "+result+" to the caller.",[...stack.map((v,i)=>c("Frame "+i,"fact("+v+")")),c("Returned",result,true)],k===n?String(result):undefined,"timeline"));}
 return frames;
 },"Descend to zero, then multiply on return.","The factorial base case returns 1, not 0."),
 lab("story-tree-inorder","Left, node, right","Visit a three-node tree without assuming its values are sorted.",[control("root","Root",0,12,5),control("left","Left leaf",0,12,2),control("right","Right leaf",0,12,8)],({root,left,right})=>{
 const nodes=[c("Root",root),c("Left leaf",left),c("Right leaf",right)];const order=[left,root,right];
 return [f("Tree","The child links, not the numeric values, determine inorder.",nodes,undefined,"relation"),...order.map((v,i)=>f("Emit "+["left","root","right"][i],"Visit in left-node-right order.",[...nodes,c("Visited",order.slice(0,i+1).join(" "),true)],i===2?order.join(" "):undefined,"relation"))];
 },"Visit left subtree, node, right subtree.","Inorder of an arbitrary binary tree need not be sorted."),
 lab("story-graph-bfs","Layers of distance","Use visited-on-enqueue on an undirected unweighted graph.",[control("direct","Direct edge 0–3 (0=no, 1=yes)",0,1,0),control("isolated","Target isolated (0=no, 1=yes)",0,1,0)],({direct,isolated})=>{
 const g=isolated?[[1,2],[0],[0],[]]:[[1,2],[0,3],[0,3],[1,2]];if(direct&&!isolated){g[0].push(3);g[3].push(0);}
 const d=[0,-1,-1,-1],q=[0];const cells=()=>[c("Queue",q.join(", ")||"empty"),...d.map((v,i)=>c("Distance "+i,v))];const frames=[f("Start","Mark source distance 0 when enqueuing.",cells(),undefined,"timeline")];
 while(q.length){const u=q.shift()!;for(const v of g[u])if(d[v]===-1){d[v]=d[u]+1;q.push(v);}frames.push(f("Explore "+u,"Enqueue only vertices not yet discovered.",cells(),undefined,"timeline"));}
 return [...frames,f("Distance","Read the target distance; -1 means unreachable.",cells(),String(d[3]),"timeline")];
 },"Mark visited when enqueuing.","Count edges, not vertices."),
 lab("story-fib-memo","Reuse completed calls","Observe memo hits and newly completed Fibonacci subproblems.",[control("n","Nonnegative n",0,9,6)],({n})=>{
 const memo=new Map<number,number>();const frames:Frame[]=[];const cells=()=>Array.from(memo).sort((a,b)=>a[0]-b[0]).map(([k,v])=>c("fib("+k+")",v));
 const solve=(k:number):number=>{if(memo.has(k)){frames.push(f("Cache hit "+k,"Reuse the stored result.",[...cells(),c("Read",memo.get(k),true)],undefined,"timeline"));return memo.get(k)!;}const v=k<2?k:solve(k-1)+solve(k-2);memo.set(k,v);frames.push(f("Store "+k,"Save the completed subproblem.",cells(),undefined,"timeline"));return v;};
 const result=solve(n);return [...frames,f("Result","Read the requested result from the solved subproblems.",[...cells(),c("Answer",result,true)],String(result),"timeline")];
 },"Store a result after solving the subproblem.","Memoization does not change the recurrence."),
 lab("story-greedy-intervals","Earliest finish first","Select compatible half-open meetings.",[control("omit","Remove [2,3) (0=no, 1=yes)",0,1,0),control("longEnd","Long meeting end",3,6,4)],({omit,longEnd})=>{
 const a=[[0,longEnd],[0,2],...(omit?[]:[[2,3]]),[3,5]].sort((u,v)=>u[1]-v[1]);let end=-Infinity;const chosen:number[][]=[];const frames=[f("Sort","Consider meetings in ascending finish time.",a.map(v=>c("Meeting","["+v.join(",")+")")),undefined,"timeline")];
 for(const v of a){const ok=v[0]>=end;if(ok){chosen.push(v);end=v[1];}frames.push(f(ok?"Accept":"Skip",ok?"Starts after or at the previous finish.":"Overlaps the chosen meeting.",[c("Candidate","["+v.join(",")+")",true),c("Chosen",chosen.map(x=>"["+x.join(",")+")").join(" ")||"none"),c("Finish",end)],undefined,"timeline"));}
 return [...frames,f("Count","This greedy rule maximizes the unweighted interval count.",[c("Selected",chosen.length,true)],String(chosen.length),"timeline")];
 },"Pick earliest compatible finish.","Earliest start is not the optimal rule in general.")
];
export const dsaStoryBindings:Readonly<Record<string,string>>={
 "dsa.arrays.traversal.01":"story-array-traversal",
 "dsa.prefix_sum.01":"story-prefix-range",
 "dsa.hashing.frequency.01":"story-hash-frequency",
 "dsa.recursion.factorial.01":"story-factorial",
 "dsa.trees.traversal.01":"story-tree-inorder",
 "dsa.graph.bfs.01":"story-graph-bfs",
 "dsa.dp.fibonacci.01":"story-fib-memo",
 "dsa.greedy.01":"story-greedy-intervals"
};
