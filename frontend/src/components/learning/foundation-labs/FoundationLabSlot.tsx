import FoundationDemo from "./FoundationDemo";
import SlidingWindowLab from "./SlidingWindowLab";
import {demoForLesson} from "./registry";

/** Loaded only in explicitly enabled curriculum review environments. */
export default function FoundationLabSlot({lessonSlug,preferredLanguage}:{lessonSlug:string;preferredLanguage:string}){
 if(lessonSlug === "dsa.sliding_window.max_sum.01") return <SlidingWindowLab/>;
 const lab=demoForLesson(lessonSlug);
 return lab?<FoundationDemo key={lessonSlug+":"+lab.id+":"+preferredLanguage} demo={lab} preferredLanguage={preferredLanguage}/>:null;
}
