import type {Demo} from "./contracts";
const A=[12,25,38,49,60];
export const arrays:Demo={
 id:"arrays",title:"Read an indexed collection",purpose:"An index is a position, not the stored value. These examples use zero-based indexing in C and C++ arrays, a Python list, and a Java array. Python lists are not the same memory layout as C arrays.",
 controls:[{key:"index",label:"Index",min:0,max:A.length-1,initial:2}],
 trace:({index})=>[{title:"Store values",narration:"There are five elements, with positions zero through four.",cells:A.map((v,i)=>({label:String(i),value:String(v)}))},{title:"Select an index",narration:`Read position ${index}; the selected value is ${A[index]}.`,cells:A.map((v,i)=>({label:String(i),value:String(v),active:i===index})),output:String(A[index])}],
 code:({index},l)=>({c:`int a[] = {12,25,38,49,60};\nprintf("%d", a[${index}]);`,cpp:`int a[] = {12,25,38,49,60};\nstd::cout << a[${index}];`,python:`a = [12,25,38,49,60]\nprint(a[${index}])`,java:`int[] a = {12,25,38,49,60};\nSystem.out.println(a[${index}]);`})[l],
 shortcut:"For length n, valid nonnegative positions are 0 through n−1.",trap:"C and C++ out-of-bounds access is undefined behavior; Java throws an exception. Python supports valid negative indices as well."
};
