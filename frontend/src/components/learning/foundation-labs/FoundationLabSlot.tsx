import FoundationDemo from "./FoundationDemo";
import {demoForLesson,quizDemoForLesson} from "./registry";
import AnimatedTraceQuiz from "./AnimatedTraceQuiz";

/** Loaded only in explicitly enabled curriculum review environments. */
export default function FoundationLabSlot({lessonSlug,preferredLanguage,animatedQuiz=false}:{lessonSlug:string;preferredLanguage:string;animatedQuiz?:boolean}){
 const lab=animatedQuiz?quizDemoForLesson(lessonSlug):demoForLesson(lessonSlug);
 return lab?.quizScene?<AnimatedTraceQuiz key={lessonSlug+":"+lab.id} demo={lab}/>:lab?<FoundationDemo key={lessonSlug+":"+lab.id+":"+preferredLanguage} demo={lab} preferredLanguage={preferredLanguage}/>:null;
}
