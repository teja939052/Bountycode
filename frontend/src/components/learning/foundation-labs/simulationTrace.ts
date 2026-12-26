import type {Demo,Frame,Prediction} from "./contracts";
/** A presentation cursor is never an execution engine. Only the pure authored trace computes state. */
export type Snapshot=Readonly<{step:number;instruction:string;watch:Readonly<Frame["cells"]>;frame:Frame}>;
export function buildTrace(demo:Demo,inputs:Record<string,number>,mode:"predict"|"observe"="predict"):readonly Snapshot[]{
 const frames=demo.trace({...inputs});
 if(!frames.length||frames.length>100)throw Error("Simulation must have 1–100 snapshots");
 return Object.freeze(frames.map((frame,step)=>{
  if(mode==="predict"&&new Set(frame.cells.map(c=>c.label)).size!==frame.cells.length)throw Error("Duplicate watcher identity");
  const q=frame.prediction;
  if(mode==="predict"&&step>0&&(!q||!q.choices.includes(q.correct)||new Set(q.choices).size!==q.choices.length))throw Error("Invalid prediction at "+step);
  if(q?.visualTargets?.some(t=>!q.choices.includes(t.choice)||t.kind==="cell"&&!frames[step-1]?.cells.some(c=>c.label===t.target)))throw Error("Invalid visual target at "+step);
  const codeState=frame.codeState?Object.freeze({...frame.codeState,badges:frame.codeState.badges?Object.freeze({...frame.codeState.badges}):undefined}):undefined;
  if(codeState&&(!demo.sourceCode||!Number.isInteger(codeState.activeLine)||codeState.activeLine<1||codeState.activeLine>demo.sourceCode.lines.length))throw Error("Invalid source line at "+step);
  const focus=frame.focus?Object.freeze({activeIds:Object.freeze([...frame.focus.activeIds]),eliminatedIds:Object.freeze([...frame.focus.eliminatedIds])}):undefined;
  if(focus&&[...focus.activeIds,...focus.eliminatedIds].some(id=>!frame.cells.some(c=>c.label===id)))throw Error("Invalid focus identity at "+step);
  const snapshot:Frame={...frame,codeState,focus,cells:frame.cells.map(c=>Object.freeze({...c})),...(q?{prediction:{...q,choices:[...q.choices],visualTargets:q.visualTargets?.map(t=>Object.freeze({...t}))}}:{})};
  Object.freeze(snapshot.cells);if(snapshot.prediction){Object.freeze(snapshot.prediction.choices);if(snapshot.prediction.visualTargets)Object.freeze(snapshot.prediction.visualTargets);Object.freeze(snapshot.prediction)}
  Object.freeze(snapshot);return Object.freeze({step,instruction:snapshot.title,watch:snapshot.cells,frame:snapshot});
 }));
}
export const COMMIT_PHASE=.85;
export function clampPosition(position:number,unlocked:number):number{return Number.isFinite(position)?Math.max(0,Math.min(unlocked,position)):0}
export function unlockedStep(trace:readonly Snapshot[],questionIndex:number,revealed:boolean){
 return Math.max(0,Math.min(trace.length-1,questionIndex+(revealed?1:0)));
}
export function sampleTrace(trace:readonly Snapshot[],position:number,unlocked:number,waiting:boolean){
 const cap=Math.max(0,Math.min(trace.length-1,unlocked)),at=clampPosition(position,cap);
 const floor=Math.floor(at),fraction=at-floor;
 // Exact boundary belongs to the committed snapshot. An active, uncommitted prediction must not expose its next frame.
 const settled=fraction===0,showPrevious=settled&&floor>0&&!(waiting&&floor===cap);
 const from=showPrevious?floor-1:floor,to=showPrevious?floor:Math.min(floor+1,cap),phase=showPrevious?1:fraction;
 const before=trace[from],after=trace[to],transition=from!==to;
 const current=transition&&phase>=COMMIT_PHASE?after:before;
 return {position:at,before:before.frame,after:transition?after.frame:before.frame,prediction:transition?after.frame.prediction:undefined,phase,current};
}
export function ghostFor(q:Prediction|undefined,choice:string|null,revealed:boolean){
 return revealed&&q&&choice!==null&&choice!==q.correct?{choice,actual:q.correct,target:q.target,visual:q.visualTargets?.find(t=>t.choice===choice)}:null;
}
