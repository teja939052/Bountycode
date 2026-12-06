import type {Demo,Frame,Language} from "./contracts";

const cell=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:string):Frame=>({title,narration,cells,...(output===undefined?{}:{output})});
const show=(name:string,l:Language)=>l==="python"?`print(${name})`:l==="java"?`System.out.println(${name});`:l==="cpp"?`std::cout << ${name};`:`printf("%d", ${name});`;
export const booleanGate:Demo={
 id:"beginner-boolean-gate",title:"Which requirements open the gate?",
 purpose:"An access rule can require all conditions or accept alternatives. Change the inputs and compare AND with OR before choosing the operator in code.",
 controls:[{key:"a",label:"Member (0=no, 1=yes)",min:0,max:1,initial:0},{key:"b",label:"Coupon (0=no, 1=yes)",min:0,max:1,initial:1},{key:"or",label:"Rule (0=AND, 1=OR)",min:0,max:1,initial:1}],
 trace:({a,b,or})=>{
  const pass=or?Boolean(a||b):Boolean(a&&b);
  return [frame("Input conditions","Two independent requirements can each be true or false.",[cell("Member",a?"TRUE":"FALSE"),cell("Coupon",b?"TRUE":"FALSE")]),
   frame("Combine",or?"OR requires at least one true condition.":"AND requires both conditions to be true.",[cell("Member",a),cell(or?"OR":"AND","evaluate",true),cell("Coupon",b)]),
   frame("Decision",pass?"The rule accepts these inputs.":"The rule rejects these inputs.",[cell("Eligible",pass?"YES":"NO",true)],pass?"1":"0")];
 },
 code:({a,b,or},l)=>l==="python"?`a = ${Boolean(a)?"True":"False"}\nb = ${Boolean(b)?"True":"False"}\nprint(int(a ${or?"or":"and"} b))`:l==="java"?`boolean a = ${Boolean(a)}, b = ${Boolean(b)};\nint result = (a ${or?"||":"&&"} b) ? 1 : 0;\n${show("result",l)}`:`int a = ${a}, b = ${b};\nint result = (a ${or?"||":"&&"} b) ? 1 : 0;\n${show("result",l)}`,
 shortcut:"Translate 'both' to AND and 'at least one' to OR. This lab prints 1 for true and 0 for false.",trap:"OR is inclusive: both true also satisfies OR."
};
export const optionalWithdrawal:Demo={
 id:"beginner-single-if",title:"Execute only when the guard allows it",
 purpose:"An if statement can skip a state change while allowing the rest of the program to continue.",
 controls:[{key:"balance",label:"Starting balance",min:0,max:200,initial:80},{key:"fee",label:"Withdrawal amount",min:1,max:100,initial:100}],
 trace:({balance,fee})=>{
  const pass=balance>=fee,remaining=pass?balance-fee:balance;
  return [frame("Initial state","A withdrawal is requested; no value has changed.",[cell("Balance",balance),cell("Requested",fee)]),
   frame("Guard","Is balance at least the requested amount?",[cell("Condition",balance+" >= "+fee,true),cell("Result",pass?"TRUE":"FALSE")]),
   frame(pass?"Execute body":"Skip body",pass?"Subtract only after the guard succeeds.":"Do not subtract when the guard fails.",[cell("Balance",remaining,true)]),
   frame("Continue","The next statement reports the current balance in either case.",[cell("Final balance",remaining)],String(remaining))];
 },
 code:({balance,fee},l)=>l==="python"?`balance = ${balance}\nfee = ${fee}\nif balance >= fee:\n    balance -= fee\nprint(balance)`:`int balance = ${balance}, fee = ${fee};\nif (balance >= fee) {\n    balance -= fee;\n}\n${show("balance",l)}`,
 shortcut:"Evaluate the condition using current state, execute the body only if true, then continue.",trap:"The statement after the if body executes regardless of the branch result."
};
export const threshold:Demo={
 id:"beginner-boundary",title:"Find the input that breaks a threshold",
 purpose:"Strict and inclusive comparisons differ exactly at equality. Explore the three neighboring cases before choosing a guard.",
 controls:[{key:"cutoff",label:"Minimum qualifying score",min:1,max:99,initial:40},{key:"inclusive",label:"Comparison (0=>, 1=>=)",min:0,max:1,initial:1}],
 trace:({cutoff,inclusive})=>{
  const scores=[cutoff-1,cutoff,cutoff+1],accepted=scores.map(s=>inclusive?s>=cutoff:s>cutoff);
  const f:Frame[]=[frame("Three boundary tests","Try one below, one equal and one above the threshold.",scores.map(s=>cell("Test score",s)))];
  for(let i=0;i<scores.length;i++)f.push(frame("Test "+scores[i],"Evaluate "+scores[i]+(inclusive?" >= ":" > ")+cutoff+".",scores.map((s,j)=>cell(String(s),j<=i?(accepted[j]?"PASS":"FAIL"):"?",j===i))));
  return [...f,frame("Compare","The equality case distinguishes the two guards.",scores.map((s,i)=>cell(String(s),accepted[i]?"PASS":"FAIL",i===1)),accepted.map(v=>v?"1":"0").join(","))];
 },
 code:({cutoff,inclusive},l)=>{
  const op=inclusive?">=":">";
  if(l==="python")return `cutoff = ${cutoff}\nresults = [int(s ${op} cutoff) for s in range(cutoff-1, cutoff+2)]\nprint(",".join(map(str, results)))`;
  const expr=l==="java"?`System.out.print(s ${op} cutoff ? 1 : 0);\n    if(s < cutoff+1) System.out.print(",");`:l==="cpp"?`std::cout << (s ${op} cutoff ? 1 : 0);\n    if(s < cutoff+1) std::cout << ",";`:`printf("%d", s ${op} cutoff ? 1 : 0);\n    if(s < cutoff+1) printf(",");`;
  return `int cutoff = ${cutoff};\nfor(int s=cutoff-1; s<=cutoff+1; s++) {\n    ${expr}\n}`;
 },
 shortcut:"Test threshold−1, threshold and threshold+1. Predict 1 for pass, 0 for fail, in order separated by commas.",trap:"Testing only clearly passing or failing values cannot distinguish > from >=."
};
export const beginnerDecisionLabs=[booleanGate,optionalWithdrawal,threshold];
