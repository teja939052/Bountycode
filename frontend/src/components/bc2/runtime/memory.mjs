// Symbolic C memory, not native execution. Addresses are cell indices.
export function initial(values=[10,20,30]) {
 if(!Array.isArray(values)||values.length<1||values.length>16||values.some(v=>!Number.isSafeInteger(v)||Math.abs(v)>9999)) throw Error('Enter 1–16 bounded integers');
 return {cells:[...values],pointer:0,alive:true,log:[]};
}
export function transition(s,a){
 const n={...s,cells:[...s.cells],log:[...s.log]};
 const fail=m=>({...n,log:[...n.log,m],error:m});
 delete n.error;
 if(a.type==='reset') return initial(a.values);
 if(a.type==='free'){if(!s.alive)return fail('Double free: undefined behavior');n.alive=false;n.log.push('Allocation lifetime ended');return n;}
 if(a.type==='move'){if(!s.alive)return fail('Pointer arithmetic after lifetime ended is not modeled');if(!Number.isInteger(a.offset)||s.pointer+a.offset<0||s.pointer+a.offset>s.cells.length)return fail('Pointer outside array and one-past range');n.pointer+=a.offset;n.log.push(`Pointer now at index ${n.pointer}`);return n;}
 if(!['read','write'].includes(a.type))throw Error('Unsupported action');
 if(!s.alive)return fail('Use after free: undefined behavior');
 if(s.pointer===s.cells.length)return fail('One-past pointer cannot be dereferenced');
 if(a.type==='write'){if(!Number.isSafeInteger(a.value)||Math.abs(a.value)>9999)return fail('Invalid integer');n.cells[n.pointer]=a.value;n.log.push(`Stored ${a.value}`);}else n.log.push(`Read ${n.cells[n.pointer]}`);
 return n;
}
// C++ ownership model: unique owner, explicit move, destruction.
export function ownership(){return {owner:'a',alive:true,value:42,log:[]};}
export function ownStep(s,a){const n={...s,log:[...s.log]};const fail=m=>({...n,error:m,log:[...n.log,m]});delete n.error;
 if(!['a','b'].includes(a.name))return fail('Unknown variable');
 if(a.type==='move'){if(!s.alive||s.owner!==a.name)return fail('Source is empty');n.owner=a.name==='a'?'b':'a';n.log.push(`Ownership transferred to ${n.owner}`);}
 else if(a.type==='read'){if(!s.alive||s.owner!==a.name)return fail('Empty unique_ptr cannot be dereferenced');n.log.push(`Read ${s.value}`);}
 else if(a.type==='reset'){if(s.owner===a.name&&s.alive){n.alive=false;n.owner=null;n.log.push('Object destroyed');}else n.log.push('Empty owner: no object destroyed');}
 else throw Error('Unsupported action');return n;}
