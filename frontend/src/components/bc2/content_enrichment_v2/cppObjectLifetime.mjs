// Bounded C++ reference and automatic-object lifetime projections.
// These traces explain language behavior; they do not claim compiler output.
const identifier=/^[A-Za-z_][A-Za-z0-9_]*$/;
const numberPattern=/^-?\d+$/;
const maxObjects=8;

function frame(title,detail,headers,rows,stage){
  return {title,detail,cells:[],headers,rows,stage};
}
function valuesList(raw,label){
  const values=String(raw??"").split(",").map(value=>value.trim()).filter(Boolean);
  if(!values.length||values.length>maxObjects)throw Error(`Enter between 1 and ${maxObjects} ${label}.`);
  return values;
}
function parsedObjects(raw){
  const pairs=valuesList(raw,"value objects").map(entry=>{
    const [name,value,...rest]=entry.split(":").map(part=>part.trim());
    if(rest.length||!identifier.test(name??"")||!numberPattern.test(value??""))throw Error("Use name:whole-number pairs such as x:3,y:8.");
    const number=Number(value);
    if(!Number.isSafeInteger(number)||Math.abs(number)>1000000)throw Error("Use safe whole-number object values.");
    return [name,number];
  });
  if(new Set(pairs.map(([name])=>name)).size!==pairs.length)throw Error("Each value object needs a unique name.");
  return new Map(pairs);
}
function referenceTrace(input){
  const objects=parsedObjects(input.objects);
  const reference=String(input.reference??"").trim();
  const target=String(input.bind??"").trim();
  const source=String(input.assignFrom??"").trim();
  if(!identifier.test(reference)||objects.has(reference))throw Error("Use a distinct valid name for the lvalue reference.");
  if(!objects.has(target))throw Error("Bind the reference to a listed object.");
  if(!objects.has(source))throw Error("Assign from a listed value object.");
  const rows=()=>[...objects].map(([name,value])=>[name,String(value),name===target?`Referred by ${reference}`:"Value object"]);
  const frames=[frame("Create value objects","Each named variable is a distinct object with its own stored value.",
    ["Object","Value","Role"],rows(),"create")];
  frames.push(frame("Bind the lvalue reference",`${reference} is initialized to refer to ${target}. An lvalue reference does not become a new object.`,
    ["Object","Value","Role"],[...rows(),[reference,"—",`Alias of ${target}`]],"bind"));
  const oldValue=objects.get(target),assignedValue=objects.get(source);
  objects.set(target,assignedValue);
  frames.push(frame("Assign through the reference",`${reference} = ${source} copies ${assignedValue} into the referred object ${target}. The reference remains bound to ${target}; its stored value changes from ${oldValue} to ${assignedValue}.`,
    ["Object","Value","Role"],[...rows(),[reference,"—",`Still aliases ${target}`]],"assign"));
  return {frames,result:assignedValue};
}
function scopeTrace(input){
  const resources=valuesList(input.resources,"automatic resource-owning objects");
  if(resources.some(name=>!identifier.test(name)))throw Error("Use valid C++ identifiers for resource-owning objects.");
  if(new Set(resources).size!==resources.length)throw Error("Each automatic object needs a unique name.");
  const exit=String(input.exit??"").trim();
  if(!["normal","exception"].includes(exit))throw Error("Choose normal scope exit or exception unwinding.");
  const rows=resources.map((name,index)=>[name,"constructed",String(index+1)]);
  const frames=[frame("Construct automatic objects","Each RAII object acquires or owns its resource as construction completes.",
    ["Object","Lifetime state","Construction order"],[],"empty-scope")];
  resources.forEach((name,index)=>{
    frames.push(frame(`Construct ${name}`,`The object is fully constructed and its resource is owned by its lifetime.`,
      ["Object","Lifetime state","Construction order"],rows.slice(0,index+1),"construct"));
  });
  const reason=exit==="exception"?"ordinary exception unwinding":"normal scope exit";
  const destroyed=new Set();
  [...resources].reverse().forEach(name=>{
    const originalIndex=resources.indexOf(name);
    destroyed.add(name);
    frames.push(frame(`Destroy ${name}`,`${reason} destroys fully constructed automatic objects in reverse construction order; ${name}'s destructor releases its resource.`,
      ["Object","Lifetime state","Construction order"],resources.map((object,order)=>[
        object,destroyed.has(object)?"destructor ran":"alive",String(order+1),
      ]),"destroy"));
  });
  return {frames,result:resources.length};
}

export function runCppObjectLifetime(input){
  const mode=String(input.mode??"");
  if(mode==="reference")return referenceTrace(input);
  if(mode==="scope")return scopeTrace(input);
  throw Error("Choose reference aliasing or RAII scope lifetime.");
}
function vectorReserve(input){
 const mode=String(input.request??'').trim();
 if(!['exceed','equal'].includes(mode))throw Error('Choose exceed or equal.');
 const exceed=mode==='exceed';
 const source=['#include <vector>','int main() {','  std::vector<int> v{1, 2};','  auto it = v.begin();',`  v.reserve(v.capacity()${exceed?' + 1':''});`,'  // Reacquire after reallocation; never use an invalidated iterator.','}'].join('\n');
 const frames=[
  {title:'Create vector',detail:'The vector contains two elements; capacity is implementation dependent.',source_line:3,cells:[{label:'Values',value:'[1, 2]'}]},
  {title:'Acquire iterator',detail:'it identifies the first element before reserve.',source_line:4,cells:[{label:'Iterator',value:'valid'},{label:'Target',value:'first element'}]},
  {title:'Request capacity',detail:exceed?'A request above current capacity requires reallocation and invalidates all iterators, pointers and references.':'A request equal to current capacity does not reallocate; existing iterators remain valid.',source_line:5,cells:[{label:'Request',value:exceed?'capacity + 1':'capacity'},{label:'Iterator',value:exceed?'invalidated':'valid'}]},
  {title:'Continue safely',detail:exceed?'Acquire a new iterator from the vector before using it.':'The existing iterator remains usable because reserve did not reallocate.',source_line:6,cells:[{label:'Next action',value:exceed?'reacquire iterator':'iterator remains valid'}]},
 ];
 return {source,frames,result:exceed?'invalidated':'valid'};
}
export const cppObjectLifetime={cppObjectLifetime:runCppObjectLifetime,cppVectorReserve:vectorReserve};
