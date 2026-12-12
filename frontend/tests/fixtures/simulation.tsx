// Dev-server fixture, not an application route or production entry point.
import React,{useState} from "react";
import {createRoot} from "react-dom/client";
import AnimatedTraceQuiz from "../../src/components/learning/foundation-labs/AnimatedTraceQuiz";
import {beginnerQuizLabs} from "../../src/components/learning/foundation-labs/beginnerQuizLabs";
import {binarySearchQuiz} from "../../src/components/learning/foundation-labs/binarySearchQuiz";
const showcases=[...beginnerQuizLabs,binarySearchQuiz];
function Fixture(){const [id,setId]=useState("quiz-state-04");
 const demo=showcases.find(d=>d.id===id)!;
 return <main style={{maxWidth:720,margin:"auto",padding:8,fontFamily:"system-ui"}}><button type="button" onClick={()=>setId("quiz-loops-15")}>Primitive showcase: running sum</button><button type="button" onClick={()=>setId(binarySearchQuiz.id)}>Primitive showcase: binary search</button><label>Fixture lesson<select aria-label="Fixture lesson" value={id} onChange={e=>setId(e.target.value)}>{showcases.map(d=><option key={d.id} value={d.id}>{d.id}</option>)}</select></label><AnimatedTraceQuiz key={id} demo={demo}/></main>
}
createRoot(document.getElementById("root")!).render(<Fixture/>);
