import React,{useState} from "react";
import {createRoot} from "react-dom/client";
import "../../src/index.css";
import FoundationDemo from "../../src/components/learning/foundation-labs/FoundationDemo";
import {rolloutActivities} from "../../src/components/learning/foundation-labs/rolloutActivityRegistry";
import {rolloutDsaLabIdentities} from "../../src/components/learning/foundation-labs/rolloutDsaLabIdentities";
import {demoForLesson} from "../../src/components/learning/foundation-labs/registry";
import {initialValues,updateControl} from "../../src/components/learning/foundation-labs/contracts";
const labs=[...rolloutActivities.map(d=>({id:d.id,demo:d})),...Object.keys(rolloutDsaLabIdentities).map(id=>({id,demo:demoForLesson(id)!}))];
function Harness(){
 const [index,setIndex]=useState(0);
 const {id,demo}=labs[index];
 const c=demo.controls[0],value=c.initial===c.min?c.max:c.min;
 const expected=demo.trace(updateControl(demo,initialValues(demo),c.key,value)).at(-1)?.output;
 return <div className="mx-auto max-w-4xl p-2" data-lab-id={id} data-expected={expected} data-max={String(value===c.max)} data-count={labs.length}>
   <label>Verification fixture<select aria-label="Lab fixture" value={index} onChange={e=>setIndex(Number(e.target.value))}>
    {labs.map((lab,i)=><option key={lab.id} value={i}>{lab.id}</option>)}
   </select></label>
   <FoundationDemo key={id} demo={demo} preferredLanguage="python"/>
 </div>;
}
createRoot(document.getElementById("root")!).render(<Harness/>);
