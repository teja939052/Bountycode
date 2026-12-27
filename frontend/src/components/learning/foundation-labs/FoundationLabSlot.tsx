import {lazy, Suspense, useEffect, useState} from "react";
import type {Demo} from "./contracts";
import SlidingWindowLab from "./SlidingWindowLab";

const FoundationDemo = lazy(() => import("./FoundationDemo"));

type LoadedLab =
  | {kind: "sliding-window"; demo?: never}
  | {kind: "foundation"; demo: Demo}
  | null;

/** Loaded only in explicitly enabled curriculum review environments. */
export default function FoundationLabSlot({lessonSlug,preferredLanguage}:{lessonSlug:string;preferredLanguage:string}){
 const [loaded,setLoaded]=useState<LoadedLab>(null);

 useEffect(()=>{
  let active=true;
  if(lessonSlug === "dsa.sliding_window.max_sum.01"){
   setLoaded({kind:"sliding-window"});
  }else{
   setLoaded(null);
   void import("./registry").then(({demoForLesson})=>{
    if(!active)return;
    const demo=demoForLesson(lessonSlug);
    setLoaded(demo?{kind:"foundation",demo}:null);
   });
  }
  return()=>{active=false};
 },[lessonSlug]);

 if(!loaded) return lessonSlug ? <p role="status">Opening interactive experiment…</p> : null;
 return <Suspense fallback={<p role="status">Opening interactive experiment…</p>}>
  {loaded.kind === "sliding-window"
   ? <SlidingWindowLab/>
   : <FoundationDemo key={lessonSlug+":"+loaded.demo.id+":"+preferredLanguage} demo={loaded.demo} preferredLanguage={preferredLanguage}/>} 
 </Suspense>;
}
