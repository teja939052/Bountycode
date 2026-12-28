import type {Demo,Frame,Language} from "./contracts";

const cell=(label:string,value:unknown,active=false,status:Frame["cells"][number]["status"]="idle")=>({label,value:String(value),active,status});

export const variables:Demo={
 id:"variables",title:"Change a variable, diagnose, repair",purpose:"A variable stores a current value under a name. Change x, watch y keep its copied value, then turn on the challenge to diagnose a type mismatch and repair it with a value that satisfies the int contract.",
 controls:[
  {key:"initial",label:"Initial x",min:0,max:20,initial:5},
  {key:"replacement",label:"New x",min:0,max:20,initial:9},
  {key:"challenge",label:"Challenge (0=copy, 1=type error)",min:0,max:1,initial:0},
 ],
 trace:({initial:a=5,replacement:b=9,challenge=0})=>{
  const frames:Frame[]=[
   {title:"Assign x",narration:`x starts at ${a} and its declared type is int.`,cells:[cell("x : int",a,true,"active"),cell("contract","int")] ,layout:"relation"},
   {title:"Assign y = x",narration:`y receives the value ${a} at this moment. It is a separate int, not a live link to x.`,cells:[cell("x : int",a),cell("y : int",a,true,"active"),cell("relationship","copied value")],layout:"relation"},
   {title:"Mutate x",narration:`x changes to ${b}. y stays ${a}, because assignment copied the value rather than the future updates.`,cells:[cell("x : int",b,true,"active"),cell("y : int",a),cell("relationship","separate storage")],output:String(a),layout:"relation"},
  ];
  if(challenge===1){
   frames.push(
    {title:"Break: type mismatch",narration:"The attempted text value violates x's declared int contract, so the assignment is rejected before state changes.",cells:[cell("x : int",b),cell("attempt",'"ready"',true,"match"),cell("diagnosis","TypeError: expected int",false,"match")],output:"TypeError: expected int, got string",layout:"passage"},
    {title:"Repair the assignment",narration:`Replace the text with the numeric value ${b}. The repaired assignment changes x while y remains the copied value ${a}.`,cells:[cell("x : int",b,true,"active"),cell("y : int",a),cell("repair",`x = ${b}`,false,"checked")],output:`x=${b}; y=${a}`,layout:"relation"},
   );
  }
  return frames;
 },
 code:({initial:a,replacement:b,challenge=0},l:Language)=>{
  const print=l==="java"?"System.out.println(y);":l==="cpp"?"std::cout << y;":"printf(\"%d\", y);";
  const typed=`int x = ${a};\nint y = x;\nx = ${b};\n${print}`;
  if(challenge!==1)return l==="python"?`x = ${a}\ny = x\nx = ${b}\nprint(y)`:typed;
  if(l==="python")return `x = ${a}\ny = x\nassert isinstance("ready", int)  # TypeError\nx = ${b}\nprint(y)`;
  return `int x = ${a};\nint y = x;\nx = "ready"; // type error\nx = ${b}; // repair\n${print}`;
 },
 shortcut:"Trace the value and the type contract separately: assignment copies a value, while a repair must satisfy the declared type.",trap:"Reassigning a scalar does not update its copies. A mutable reference can share an object, and Python's normal rebinding rules differ from this explicit int contract."
};
