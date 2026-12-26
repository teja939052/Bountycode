// Dev-server fixture, not an application route or production entry point.
import React,{useState} from "react";
import {createRoot} from "react-dom/client";
import AnimatedTraceQuiz from "../../src/components/learning/foundation-labs/AnimatedTraceQuiz";
import {beginnerQuizLabs} from "../../src/components/learning/foundation-labs/beginnerQuizLabs";
import MissionLab from "../../src/components/learning/foundation-labs/MissionLab";
import {missionBatch01} from "../../src/components/learning/foundation-labs/missionBatch01";
import {demoForLesson} from "../../src/components/learning/foundation-labs/registry";
import {binarySearchQuiz} from "../../src/components/learning/foundation-labs/binarySearchQuiz";
const showcases=[...beginnerQuizLabs,binarySearchQuiz];
function Fixture(){const [id,setId]=useState("quiz-state-04");
 const batch=missionBatch01[id],demo=batch?demoForLesson(id):showcases.find(d=>d.id===id);
 if(!demo)return <p>Missing trace binding</p>;
 return <main style={{maxWidth:720,margin:"auto",padding:8,fontFamily:"system-ui"}}><button type="button" onClick={()=>setId("quiz-loops-15")}>Primitive showcase: running sum</button><button type="button" onClick={()=>setId(binarySearchQuiz.id)}>Primitive showcase: binary search</button><label>Fixture lesson<select aria-label="Fixture lesson" value={id} onChange={e=>setId(e.target.value)}>{showcases.map(d=><option key={d.id} value={d.id}>{d.id}</option>)}<optgroup label="Game mission batch 01">{Object.keys(missionBatch01).map(slug=><option key={slug} value={slug}>{slug}</option>)}</optgroup></select></label>{batch?<MissionLab key={id} demo={demo} domain={batch.domain}/>:<AnimatedTraceQuiz key={id} demo={demo}/> }</main>
}
createRoot(document.getElementById("root")!).render(<Fixture/>);
