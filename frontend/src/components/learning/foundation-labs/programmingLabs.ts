import type {Control,Demo,Frame} from "./contracts";

// Shared conceptual snapshots, not native execution or independent grading.
const c=(label:string,value:unknown,active=false)=>({label,value:String(value),active});
const f=(title:string,narration:string,cells:Frame["cells"],output?:string,layout:Frame["layout"]="relation"):Frame=>({title,narration,cells,output,layout});
const control=(key:string,label:string,min:number,max:number,initial:number):Control=>({key,label,min,max,initial});
const lab=(id:string,title:string,purpose:string,controls:Control[],trace:Demo["trace"],shortcut:string,trap:string):Demo=>({id,title,purpose,controls,trace,shortcut,trap});
export const programmingLabs:Demo[]=[
 lab("programming-struct","One record, distinct members","Observe a named field update in a C struct.",
 [control("marks","Initial marks",0,100,70),control("year","Year",1,4,1),control("next","New marks",0,100,82)],({marks,year,next})=>[
 f("Initialize","Both fields belong to one Student object.",[c("s.marks",marks),c("s.year",year)]),
 f("Select member","The dot selects marks rather than the whole struct.",[c("s.marks",marks,true),c("s.year",year)]),
 f("Write and read","Only marks changes; year stays unchanged.",[c("s.marks",next,true),c("s.year",year)],String(next))
 ],"Read the named member, not the whole record.","Updating one member does not overwrite another."),
 lab("programming-cpp-map","Find or insert a key","Compare replacing an existing key with inserting a new key.",
 [control("key","Key to write",1,3,1),control("next","New value",0,20,9)],({key,next})=>{
 const m=new Map([[1,4],[2,7]]);const cells=()=>Array.from(m).sort((a,b)=>a[0]-b[0]).map(([k,v])=>c("Key "+k,v,k===key));
 const first=f("Initial map","Two distinct keys are present.",cells());const existed=m.has(key);
 const second=f("Search for key",existed?"The key already exists.":"No entry uses this key.",[...cells(),c("Requested key",key,true)]);
 m.set(key,next);
 return [first,second,f("Write",existed?"Replace one value.":"Insert one new pair.",cells()),f("Inspect","Read the size and the value at key 1.",[c("Size",m.size),c("Value at 1",m.get(1),true)],m.size+" "+m.get(1))];
 },"Count unique keys.","An existing key write does not grow the map."),
 lab("programming-python-rebind","Follow the binding","Rebind x without changing y.",
 [control("initial","Initial integer",0,20,7),control("change","New integer for x",0,20,12)],({initial,change})=>[
 f("Bind x","x refers to the initial integer.",[c("x",initial,true)]),
 f("Bind y","y = x copies the current reference.",[c("x",initial),c("y",initial,true)]),
 f("Rebind x","Only x receives the new binding.",[c("x",change,true),c("y",initial)],String(initial))
 ],"Follow y's original binding.","Rebinding x does not rebind y."),
 lab("programming-python-list","Replace or append","Observe the difference between indexed assignment and append.",
 [control("next","New value",0,20,9),control("append","Operation (0=replace index 1, 1=append)",0,1,0)],({next,append})=>{
 const a=[4,8,12];const cells=()=>a.map((v,i)=>c("Index "+i,v,i===(append?a.length-1:1)));
 const first=f("Three positions","Indices start at zero.",cells(),undefined,"array");
 if(append)a.push(next);else a[1]=next;
 return [first,f(append?"Append":"Replace",append?"Append creates a fourth position.":"The second position is updated.",cells(),undefined,"array"),f("Read","Read index 1 and count the list elements.",[c("Index 1",a[1]),c("Length",a.length)],a[1]+" "+a.length)];
 },"Read the index and length separately.","Replacement is not insertion."),
 lab("programming-python-dict","Named keys","Compare an existing key update with a new key.",
 [control("insert","Key (0=pen, 1=bag)",0,1,0),control("next","Quantity",0,20,8)],({insert,next})=>{
 const m=new Map([["pen",3],["book",5]]);const key=insert?"bag":"pen";const cells=()=>Array.from(m).map(([k,v])=>c(k,v,k===key));
 const first=f("Initial stock","Two named keys have quantities.",cells());m.set(key,next);
 return [first,f("Set key",insert?"A new key is added.":"The existing value is replaced.",cells()),f("Read","Read pen and the number of entries.",[c("pen",m.get("pen")),c("Length",m.size)],m.get("pen")+" "+m.size)];
 },"Lookup uses key identity.","Do not confuse keys and positions."),
 lab("programming-java-interface","Contract and implementation","Follow a method call through an interface reference.",
 [control("implementation","Implementation (0=Fixed, 1=Alternate)",0,1,0),control("fixed","Fixed.read result",0,20,4),control("alternate","Alternate.read result",0,20,9)],({implementation,fixed,alternate})=>{
 const name=implementation?"Alternate":"Fixed",value=implementation?alternate:fixed;
 return [f("Contract","Meter declares int read().",[c("Meter","read(): int")]),f("Bind","The interface reference points to a concrete object.",[c("m","Meter"),c("Object",name,true)]),f("Dispatch","The call executes "+name+".read().",[c("Call","m.read()"),c("Implementation",name,true),c("Return",value)],String(value))];
 },"Find the concrete object behind the reference.","An interface reference does not erase the implementation."),
 lab("programming-pseudo-trace","Trace assignment order","Move an update before or after an arithmetic assignment.",
 [control("x","Initial x",0,20,5),control("y","Initial y",0,20,10),control("next","New x",0,20,2),control("early","Update before sum (0=no, 1=yes)",0,1,0)],({x,y,next,early})=>{
 let current=x;const cells=(sum:unknown)=>[c("x",current),c("y",y),c("sum",sum)];
 const frames=[f("Initialize","Record x and y.",cells("?"),undefined,"timeline")];
 if(early){current=next;frames.push(f("Update x","The new value is stored before computing sum.",cells("?"),undefined,"timeline"));}
 const sum=current+y;frames.push(f("Assign sum","Evaluate x + y using the current state.",cells(sum),undefined,"timeline"));
 if(!early){current=next;frames.push(f("Update x","sum has already been assigned; it does not recalculate.",cells(sum),undefined,"timeline"));}
 return [...frames,f("Print sum","Read the stored sum.",cells(sum),String(sum),"timeline")];
 },"Evaluate the right side at the assignment.","A stored value is not a live formula.")
];
export const programmingBindings:Readonly<Record<string,string>>={
 "c.structs.definition.01":"programming-struct",
 "cpp.stl.map.01":"programming-cpp-map",
 "python.variables.types.01":"programming-python-rebind",
 "python.collections.lists.01":"programming-python-list",
 "python.collections.dicts.01":"programming-python-dict",
 "java.interfaces.01":"programming-java-interface",
 "pseudocode.tracing.01":"programming-pseudo-trace"
};
