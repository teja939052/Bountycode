// Presentation-only rubric. It never certifies correctness or runtime evidence.
const EVIDENCE_LABELS={authored_model:"Authored model · not recorded execution",runtime_trace:"Recorded runtime trace",browser_observation:"Browser observation · not grading evidence",static_ast:"Static AST structure · not runtime values"};
const state=frame=>Array.isArray(frame?.cells)?JSON.stringify(frame.cells.map(c=>[c?.label,c?.value])):null;
export function assessVisualFrames(frames,evidence="authored_model"){
 const issues=[];
 if(!Array.isArray(frames)||frames.length<2||frames.length>80)return {ok:false,score:0,changedTransitions:0,issues:["frame_count_out_of_bounds"],evidenceLabel:EVIDENCE_LABELS[evidence]??"Unclassified evidence"};
 let previous=null,changedTransitions=0;
 for(const frame of frames){
  if(!frame||typeof frame!=="object"){issues.push("frame_not_object");continue;}
  if(typeof frame.caption!=="string"||!frame.caption.trim())issues.push("missing_caption");
  const current=state(frame); if(current===null)issues.push("missing_cells"); else if(previous!==null&&current!==previous)changedTransitions++; previous=current;
 }
 if(changedTransitions===0)issues.push("no_state_change");
 return {ok:issues.length===0,score:Math.max(0,100-25*new Set(issues).size),changedTransitions,issues:[...new Set(issues)].sort(),evidenceLabel:EVIDENCE_LABELS[evidence]??"Unclassified evidence"};
}
