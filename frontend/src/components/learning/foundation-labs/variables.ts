import type {Demo} from "./contracts";
export const variables:Demo={
 id:"variables",title:"Assignment changes a value",purpose:"A variable lets a program refer to a value by name. Watch how assigning to x changes what future reads of x produce. Assigning an integer value to another variable does not make later reassignments change that other variable.",
 controls:[{key:"initial",label:"Initial x",min:0,max:20,initial:5},{key:"replacement",label:"New x",min:0,max:20,initial:9}],
 trace:({initial:a,replacement:b})=>[
 {title:"Assign x",narration:`x starts at ${a}.`,cells:[{label:"x",value:String(a),active:true},{label:"y",value:"not assigned"}]},
 {title:"Assign y = x",narration:`y receives the integer value ${a}. Both names now read the same value.`,cells:[{label:"x",value:String(a)},{label:"y",value:String(a),active:true}]},
 {title:"Reassign x",narration:`x now reads ${b}. y still reads ${a}; reassigning x did not reassign y.`,cells:[{label:"x",value:String(b),active:true},{label:"y",value:String(a)}],output:String(a)}
 ],
 code:({initial:a,replacement:b},l)=>({c:`int x = ${a};\nint y = x;\nx = ${b};\nprintf("%d", y);`,cpp:`int x = ${a};\nint y = x;\nx = ${b};\nstd::cout << y;`,python:`x = ${a}\ny = x\nx = ${b}\nprint(y)`,java:`int x = ${a};\nint y = x;\nx = ${b};\nSystem.out.println(y);`})[l],
 shortcut:"Trace only the names that change at each assignment.",trap:"This example uses integers. References to mutable objects can share the same object; do not generalize integer assignment to mutation."
};
