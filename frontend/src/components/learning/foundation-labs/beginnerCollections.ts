import type {Demo,Frame,Language} from "./contracts";
const cell=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:string):Frame=>({title,narration,cells,...(output===undefined?{}:{output})});
const print=(l:Language,v:string)=>l==="python"?`print(${v})`:l==="java"?`System.out.println(${v});`:l==="cpp"?`std::cout << ${v};`:`printf("%d", ${v});`;
export const parameterBinding:Demo={
 id:"beginner-parameter-binding",title:"Follow an argument into a function",
 purpose:"The first argument binds to the first parameter, the second to the second. Subtraction makes ordering visible.",
 controls:[{key:"a",label:"First argument",min:-5,max:10,initial:9},{key:"b",label:"Second argument",min:-5,max:10,initial:4},{key:"swap",label:"Reverse argument order (0=no,1=yes)",min:0,max:1,initial:0}],
 trace:({a,b,swap})=>{const x=swap?b:a,y=swap?a:b;return [
 frame("Call site","Evaluate arguments in their stated positions.",[cell("Argument 1",x),cell("Argument 2",y)]),
 frame("Bind parameters","The callee receives values through its parameters.",[cell("a",x,true),cell("b",y,true)]),
 frame("Return","Subtract b from a, then return to the caller.",[cell("a − b",x-y,true)],String(x-y))];},
 code:({a,b,swap},l)=>{const args=swap?b+", "+a:a+", "+b;return l==="python"?`def difference(a,b):\n    return a-b\nprint(difference(${args}))`:`${l==="java"?"static ":""}int difference(int a,int b){ return a-b; }\n// In main or a calling function:\n${print(l,"difference("+args+")")}`;},
 shortcut:"Trace positional argument bindings before evaluating the function body.",trap:"Parameter names do not determine the order of positional arguments."
};
export const functionStack:Demo={
 id:"beginner-function-stack",title:"Watch a caller resume",
 purpose:"A nested call suspends its caller until a result returns. Each active call has its own local context.",
 controls:[{key:"x",label:"Original value",min:-5,max:10,initial:4}],
 trace:({x})=>[frame("Call outer","The caller waits for twicePlusOne to return.",[cell("main","waiting"),cell("twicePlusOne","x="+x,true)]),
 frame("Call inner","twicePlusOne calls twice with its current argument.",[cell("main","waiting"),cell("twicePlusOne","waiting"),cell("twice","x="+x,true)]),
 frame("Return inner","twice returns "+2*x+" and its call ends.",[cell("main","waiting"),cell("twicePlusOne","received "+2*x,true)]),
 frame("Return outer","Add one to the returned value and resume main.",[cell("main",2*x+1,true)],String(2*x+1))],
 code:({x},l)=>l==="python"?`def twice(x):\n    return 2*x\ndef twice_plus_one(x):\n    return twice(x)+1\nprint(twice_plus_one(${x}))`:`${l==="java"?"static ":""}int twice(int x){ return 2*x; }\n${l==="java"?"static ":""}int twicePlusOne(int x){ return twice(x)+1; }\n// In main:\n${print(l,"twicePlusOne("+x+")")}`,
 shortcut:"Track each call's arguments, waiting state and return value.",trap:"Returning from the inner call does not finish the outer call."
};
export const indexedWrite:Demo={
 id:"beginner-indexed-write",title:"Read before overwriting a value",
 purpose:"An indexed write changes one slot of a mutable sequence. A scalar copied by an earlier read keeps its old value.",
 controls:[{key:"index",label:"Index",min:0,max:2,initial:1},{key:"value",label:"Replacement",min:-5,max:10,initial:4}],
 trace:({index,value})=>{const a=[5,8,2],old=a[index];const cells=()=>a.map((x,i)=>cell("a["+i+"]",x,i===index));const f=[frame("Read","Copy the integer at the chosen index.",[...cells(),cell("saved",old,true)])];a[index]=value;return [...f,frame("Write","Replace only the chosen slot.",[...cells(),cell("saved",old)]),frame("Compare","The previously copied scalar is unchanged.",[...cells(),cell("saved",old,true)],String(old))];},
 code:({index,value},l)=>{if(l==="python")return `a = [5,8,2]\nsaved = a[${index}]\na[${index}] = ${value}\nprint(saved)`;return `${l==="java"?"int[] a":"int a[]"} = {5,8,2};\nint saved = a[${index}];\na[${index}] = ${value};\n${print(l,"saved")}`;},
 shortcut:"Separate the index, the value read, and the value written.",trap:"Replacing a slot does not change length."
};
export const shiftInsert:Demo={
 id:"beginner-shift-insert",title:"Make a gap before insertion",
 purpose:"In a contiguous buffer with one spare slot, inserting shifts the suffix right. Copy from right to left to avoid overwriting a value before it is moved.",
 controls:[{key:"index",label:"Insertion position",min:0,max:3,initial:1},{key:"value",label:"Inserted value",min:-5,max:10,initial:9}],
 trace:({index,value})=>{const a:(number|null)[]=[3,5,7,null];const cells=(active=-1)=>a.map((x,i)=>cell("slot "+i,x===null?"spare":x,i===active));const f=[frame("Reserve capacity","The first three slots contain logical elements; the fourth is spare.",cells())];for(let j=3;j>index;j--){a[j]=a[j-1];f.push(frame("Shift into "+j,"Copy from index "+(j-1)+" into "+j+".",cells(j)));}a[index]=value;return [...f,frame("Insert","Write into the gap; logical length is now four.",cells(index),a.join(","))];},
 code:({index,value},l)=>{if(l==="python")return `a = [3,5,7,None]\nfor j in range(3,${index},-1):\n    a[j] = a[j-1]\na[${index}] = ${value}\nprint(",".join(map(str,a)))`;const decl=l==="java"?"int[] a = {3,5,7,0};":"int a[] = {3,5,7,0};";const out=l==="java"?'for(int i=0;i<4;i++){ if(i>0) System.out.print(","); System.out.print(a[i]); }':l==="cpp"?'for(int i=0;i<4;i++){ if(i>0) std::cout << ","; std::cout << a[i]; }':'for(int i=0;i<4;i++){ if(i>0) printf(","); printf("%d",a[i]); }';return `${decl}\nfor(int j=3;j>${index};j--) a[j]=a[j-1];\na[${index}]=${value};\n${out}`;},
 shortcut:"With spare capacity, insertion at index i shifts n−i existing elements.",trap:"A fixed-size array must already have a spare slot; this code does not resize storage. Deletion instead shifts the suffix left."
};
export const matrixOrder:Demo={
 id:"beginner-matrix-order",title:"Choose the traversal direction",
 purpose:"Changing loop nesting changes visitation order, not the set of rectangular coordinates.",
 controls:[{key:"rows",label:"Rows",min:1,max:3,initial:2},{key:"cols",label:"Columns",min:1,max:4,initial:3},{key:"columnMajor",label:"Column-first (0=no,1=yes)",min:0,max:1,initial:0}],
 trace:({rows,cols,columnMajor})=>{const values:number[]=[],f:Frame[]=[];const coords=Array.from({length:rows*cols},(_,k)=>[Math.floor(k/cols),k%cols]);const order=columnMajor?[...coords].sort((a,b)=>a[1]-b[1]||a[0]-b[0]):coords;for(const [i,j] of order){const v=i*cols+j+1;values.push(v);f.push(frame("Visit ("+i+","+j+")","Read the current coordinate.",[...coords.map(([r,c])=>cell(r+","+c,r*cols+c+1,r===i&&c===j)),cell("Output",values.join(","))]));}return [...f,frame("Complete","Both traversal orders visit every cell.",[cell("Output",values.join(","),true)],values.join(","))];},
 code:({rows,cols,columnMajor},l)=>{const loops=columnMajor?["j","i",cols,rows]:["i","j",rows,cols];if(l==="python")return `out=[]\nfor ${loops[0]} in range(${loops[2]}):\n    for ${loops[1]} in range(${loops[3]}):\n        out.append(i*${cols}+j+1)\nprint(",".join(map(str,out)))`;const emit=l==="java"?'if(count++>0) System.out.print(","); System.out.print(value);':l==="cpp"?'if(count++>0) std::cout << ","; std::cout << value;':'if(count++>0) printf(","); printf("%d",value);';return `int count=0;\nfor(int ${loops[0]}=0;${loops[0]}<${loops[2]};${loops[0]}++) {\n  for(int ${loops[1]}=0;${loops[1]}<${loops[3]};${loops[1]}++) {\n    int value=i*${cols}+j+1;\n    ${emit}\n  }\n}`;},
 shortcut:"The outer loop chooses the major traversal dimension.",trap:"This is a logical rectangular grid; traversal order does not prove the underlying physical memory layout."
};
export const operationGrowth:Demo={
 id:"beginner-operation-growth",title:"Count operations instead of guessing speed",
 purpose:"Compare linear traversal with enumeration of all unordered pairs. Increasing input size exposes different growth rates.",
 controls:[{key:"n",label:"Number of items",min:0,max:100,initial:4}],
 trace:({n})=>[frame("Linear scan","A full scan visits each item once.",[cell("n",n),cell("Visits",n,true)]),frame("Pair enumeration","Index i can pair with n−i−1 later positions.",[cell("First index",Math.max(0,n-1)),cell("Total pairs",n*(n-1)/2,true)]),frame("Compare","For large n, pair enumeration grows quadratically.",[cell("Scan",n),cell("Pairs",n*(n-1)/2,true)],String(n*(n-1)/2))],
 shortcut:"n(n−1)/2 pair visits is Θ(n²) asymptotically; a full scan is Θ(n).",trap:"Operation counts are not measured wall-clock runtimes."
};
export const beginnerCollectionLabs=[parameterBinding,functionStack,indexedWrite,shiftInsert,matrixOrder,operationGrowth];
