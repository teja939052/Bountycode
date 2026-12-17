// Pure shared cursor, hints, and safe state differences. No grading or execution.
export function clampCursor(position,length){
 if(!Number.isSafeInteger(length)||length<=0)return 0;
 return Math.min(length-1,Math.max(0,Number.isFinite(position)?Math.trunc(position):0));
}
export function nextCursor(position,length,delta){
 return clampCursor(clampCursor(position,length)+(Number.isFinite(delta)?Math.trunc(delta):0),length);
}
export function revealHints(hints,count){
 if(!Array.isArray(hints))return [];
 return hints.filter(h=>typeof h==="string"&&h.trim()).slice(0,20).slice(0,Math.max(0,Number.isFinite(count)?Math.trunc(count):0));
}
export function changedCells(before,after){
 const prior=new Map();
 // Duplicate labels are legitimate in relations. Match by label occurrence.
 for(const c of before){const queue=prior.get(c.label)||[];queue.push(c.value);prior.set(c.label,queue);}
 return after.map(c=>({...c,active:(prior.get(c.label)||[]).shift()!==c.value}));
}
export function validGuidedLab(lab){
 return !!lab&&lab.version==="guided-trace-v1"&&typeof lab.title==="string"&&typeof lab.goal==="string"&&Array.isArray(lab.scenarios)&&lab.scenarios.length>0&&lab.scenarios.length<=12&&lab.scenarios.every(s=>s&&typeof s.label==="string"&&typeof s.setup==="string"&&Array.isArray(s.steps)&&s.steps.length>0&&s.steps.length<=100&&s.steps.every(st=>st&&typeof st.prompt==="string"&&typeof st.explanation==="string"&&Array.isArray(st.options)&&st.options.length>=2&&st.options.length<=6&&st.options.every(o=>typeof o==="string")&&Number.isInteger(st.correct_index)&&st.correct_index>=0&&st.correct_index<st.options.length&&[st.state,st.next_state].every(cells=>Array.isArray(cells)&&cells.length<=100&&cells.every(c=>c&&typeof c.label==="string"&&typeof c.value==="string"))));
}
