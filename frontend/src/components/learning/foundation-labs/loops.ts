import type {Demo,Frame} from "./contracts";
export const loops:Demo={
 id:"loops",title:"Repeat and accumulate",purpose:"A loop repeats a block while a condition holds. A running total is an accumulator. Start it at zero and trace how each iteration contributes to the result.",
 controls:[{key:"n",label:"Upper limit",min:0,max:10,initial:5}],
 trace:({n})=>{let sum=0;const frames:Frame[]=[{title:"Initialize",narration:"Set sum to zero before entering the loop.",cells:[{label:"sum",value:"0",active:true}]}];for(let i=1;i<=n;i++){sum+=i;frames.push({title:`Iteration ${i}`,narration:`Add ${i}. The running total is now ${sum}.`,cells:[{label:"i",value:String(i),active:true},{label:"sum",value:String(sum),active:true}]});}frames.push({title:"Exit",narration:`The condition is false. The final total is ${sum}.`,cells:[{label:"sum",value:String(sum)}],output:String(sum)});return frames;},
 code:({n},l)=>({c:`int sum = 0;\nfor (int i = 1; i <= ${n}; i++) sum += i;\nprintf("%d", sum);`,cpp:`int sum = 0;\nfor (int i = 1; i <= ${n}; i++) sum += i;\nstd::cout << sum;`,python:`total = 0\nfor i in range(1, ${n}+1):\n    total += i\nprint(total)`,java:`int sum = 0;\nfor (int i = 1; i <= ${n}; i++) sum += i;\nSystem.out.println(sum);`})[l],
 shortcut:"For consecutive integers 1 through n only, the sum is n(n+1)/2. Pair the first and last terms to derive it.",trap:"Do not apply the formula to arbitrary values. Python range excludes its stop value."
};
