// Local teaching state is never mastery evidence. Host owns authenticated attempts and hints.
export function traceFrames(lesson){if(!Array.isArray(lesson.trace)||lesson.trace.length<1)throw Error('Lesson needs a trace.');return lesson.trace.map((detail,i)=>({title:`Step ${i+1}`,detail,cells:[]}))}
export function reconstructionOrder(n,seed){const a=Array.from({length:n},(_,i)=>i);let x=2166136261;for(const c of String(seed))x=Math.imul(x^c.charCodeAt(0),16777619)>>>0;for(let i=n-1;i>0;i--){x=(Math.imul(x,1664525)+1013904223)>>>0;const j=x%(i+1);[a[i],a[j]]=[a[j],a[i]]}if(n>1&&a.every((v,i)=>v===i))[a[0],a[1]]=[a[1],a[0]];return a}
export function evaluateReconstruction(selected,n){return selected.length===n&&selected.every((x,i)=>x===i)}
export function defaultInputs(spec,overrides={}){return Object.fromEntries(spec.fields.map(f=>[f.key,String(overrides[f.key]??f.default)]))}
