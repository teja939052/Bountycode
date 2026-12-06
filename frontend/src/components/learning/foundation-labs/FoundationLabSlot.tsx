import FoundationDemo from "./FoundationDemo";
import {demoForLesson} from "./registry";

/** Loaded only in explicitly enabled curriculum review environments. */
export default function FoundationLabSlot({lessonSlug,preferredLanguage}:{lessonSlug:string;preferredLanguage:string}){
 const lab=demoForLesson(lessonSlug);
 return lab?<FoundationDemo key={lessonSlug+":"+lab.id+":"+preferredLanguage} demo={lab} preferredLanguage={preferredLanguage}/>:null;
}
