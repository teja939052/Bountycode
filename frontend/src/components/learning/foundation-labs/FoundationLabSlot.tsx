import FoundationDemo from "./FoundationDemo";
import {demoForLesson} from "./registry";
import AnimatedTraceQuiz from "./AnimatedTraceQuiz";

/** Loaded only in explicitly enabled curriculum review environments. */
export default function FoundationLabSlot({lessonSlug,preferredLanguage}:{lessonSlug:string;preferredLanguage:string}){
 const lab=demoForLesson(lessonSlug);
 return lab?.quizScene?<AnimatedTraceQuiz key={lessonSlug+":"+lab.id} demo={lab}/>:lab?<FoundationDemo key={lessonSlug+":"+lab.id+":"+preferredLanguage} demo={lab} preferredLanguage={preferredLanguage}/>:null;
}
