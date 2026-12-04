// Bounded symbolic accumulator, not a C/C++ interpreter.
export function initial(values) {
 if (!Array.isArray(values)||values.length>32||values.some(v=>!Number.isSafeInteger(v)||Math.abs(v)>1000000)) throw new Error('Use up to 32 integers within ±1000000');
 return {values:[...values],index:0,total:0};
}
export function step(s){return s.index>=s.values.length?s:{...s,index:s.index+1,total:s.total+s.values[s.index]};}
