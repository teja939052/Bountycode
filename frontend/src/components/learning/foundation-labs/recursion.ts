import type {Demo,Frame} from "./contracts";
export const recursion:Demo={
 id:"recursion",title:"Suspend a problem and solve a smaller one",
 purpose:"Functions create a new call context. Recursion uses that mechanism repeatedly until a base case can be answered immediately. Understanding the call stack helps with trees, divide-and-conquer and backtracking.",
 controls:[{key:"n",label:"Factorial input",min:0,max:7,initial:4}],
 trace:({n})=>{
  const stack:number[]=[],f:Frame[]=[];
  const cells=(value?:number)=>[...stack.map((v,i)=>({label:"factorial("+v+")",value:i===stack.length-1?"active":"waiting",active:i===stack.length-1})),...(value===undefined?[]:[{label:"returned value",value:String(value),active:true}])];
  for(let k=n;k>=0;k--){stack.push(k);f.push({title:"Call factorial("+k+")",narration:k===0?"The base case is 0! = 1. No further call is needed.":"Keep "+k+" waiting while the smaller factorial is calculated.",cells:cells()});}
  stack.pop();let value=1;f.push({title:"Base case returns",narration:"Return 1 to the waiting caller.",cells:cells(value)});
  while(stack.length){const k=stack.pop()!;const previous=value;value*=k;f.push({title:"Resume factorial("+k+")",narration:`Multiply ${k} by the returned ${previous}: ${value}.`,cells:cells(value)});}
  return [...f,{title:"Result",narration:"All call contexts have returned.",cells:cells(value),output:String(value)}];
 },
 code:({n},l)=>l==="python"?`def factorial(n):\n    if n == 0: return 1\n    return n * factorial(n-1)\nprint(factorial(${n}))`:l==="java"?`static int factorial(int n) {\n    if(n == 0) return 1;\n    return n * factorial(n-1);\n}\n// In main: System.out.println(factorial(${n}));`:`int factorial(int n) {\n    if(n == 0) return 1;\n    return n * factorial(n-1);\n}\n// In main: ${l==="cpp"?"std::cout << factorial("+n+");":'printf("%d", factorial('+n+'));'}`,
 shortcut:"Define a valid base case and a strictly smaller subproblem. This recursive factorial takes O(n) time and O(n) call-stack space.",
 trap:"This example accepts only nonnegative integers and limits n to prevent overflow. Missing a base case or moving away from it can exhaust the stack."
};
