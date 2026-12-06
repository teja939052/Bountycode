import type {Demo,Frame} from "./contracts";
const cell=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const frame=(title:string,narration:string,cells:Frame["cells"],output?:string):Frame=>({title,narration,cells,...(output===undefined?{}:{output})});
export const shippingRule:Demo={
 id:"ct-shipping-rule",title:"Find the rule that overrides the others",
 purpose:"A decision table makes competing requirements explicit. Compare ordinary free-shipping eligibility with a restricted-item exception.",
 controls:[{key:"member",label:"Member (0=no,1=yes)",min:0,max:1,initial:1},{key:"subtotal",label:"Subtotal",min:0,max:1000,step:100,initial:600},{key:"restricted",label:"Restricted (0=no,1=yes)",min:0,max:1,initial:1}],
 trace:({member,subtotal,restricted})=>{
  const eligible=!!member||subtotal>=500,free=eligible&&!restricted;
  return [frame("Inputs","Read the three relevant facts.",[cell("Member",member?"YES":"NO"),cell("Subtotal",subtotal),cell("Restricted",restricted?"YES":"NO")]),
  frame("Ordinary eligibility","Membership OR a subtotal at least 500 qualifies before exceptions.",[cell("Member",!!member),cell("Threshold",subtotal>=500),cell("Eligible",eligible,true)]),
  frame("Exception","Restricted items always incur shipping, even when ordinarily eligible.",[cell("Ordinary eligibility",eligible),cell("Restricted",!!restricted,true),cell("Free shipping",free?"YES":"NO")],free?"yes":"no")];
 },
 shortcut:"Free shipping = (member OR subtotal >= 500) AND NOT restricted.",trap:"Testing only a nonrestricted order misses the override rule."
};
export const monotoneCapacity:Demo={
 id:"ct-monotone-capacity",title:"Find the first feasible candidate",
 purpose:"A fixed workload needs at least its total capacity. Once a candidate can hold that total, larger capacities can too. Inspect the truth boundary before choosing binary search.",
 controls:[{key:"required",label:"Required total",min:0,max:10,initial:6}],
 trace:({required})=>{
  const values=Array.from({length:11},(_,i)=>i),f:Frame[]=[];
  f.push(frame("Candidate domain","Capacity is an integer from zero through ten.",values.map(i=>cell(String(i),"untested"))));
  for(const i of values)f.push(frame("Check "+i,i>=required?"Capacity is sufficient.":"Capacity is insufficient.",values.map(j=>cell(String(j),j>i?"?":j>=required?"TRUE":"FALSE",j===i))));
  return [...f,frame("Boundary","The first true candidate is the minimum feasible capacity.",values.map(i=>cell(String(i),i>=required?"TRUE":"FALSE",i===required)),String(required))];
 },
 shortcut:"A false-then-true predicate with a feasible candidate can be searched for its first true value.",trap:"This lab enumerates the predicate; it is not a binary-search implementation. Nonmonotone predicates need different reasoning."
};
export const connectivity:Demo={
 id:"ct-connectivity",title:"Direct connections versus reachability",
 purpose:"Undirected links can connect two vertices through intermediate vertices. Follow the reachable set as it expands.",
 controls:[{key:"ab",label:"A—B link (0=no,1=yes)",min:0,max:1,initial:1},{key:"bc",label:"B—C link (0=no,1=yes)",min:0,max:1,initial:1},{key:"cd",label:"C—D link (0=no,1=yes)",min:0,max:1,initial:0}],
 trace:({ab,bc,cd})=>{
  const adj:number[][]=[[],[],[],[]];[ab,bc,cd].forEach((v,i)=>{if(v){adj[i].push(i+1);adj[i+1].push(i);}});
  const seen=new Set([0]),queue=[0],f:Frame[]=[];
  const cells=(active=-1)=>adj.map((neighbors,i)=>cell("ABCD"[i],(seen.has(i)?"reached":"not reached")+" | links: "+(neighbors.map(j=>"ABCD"[j]).join(",")||"none"),active===i));
  f.push(frame("Start at A","Mark the starting vertex reachable.",cells(0)));
  while(queue.length){const u=queue.shift()!;for(const v of adj[u])if(!seen.has(v)){seen.add(v);queue.push(v);}
   f.push(frame("Explore "+"ABCD"[u],"Add any previously unreached neighbors.",cells(u)));}
  const result=[...seen].sort((a,b)=>a-b).map(i=>"ABCD"[i]).join(",");
  return [...f,frame("Reachable set","A path may consist of several links. Vertices outside this set cannot be reached from A.",cells(),result)];
 },
 shortcut:"Mark visited vertices and explore their neighbors until no new vertex remains.",trap:"A vertex need not have a direct edge to A to be reachable from A."
};
export const ctReasoningLabs=[shippingRule,monotoneCapacity,connectivity];
