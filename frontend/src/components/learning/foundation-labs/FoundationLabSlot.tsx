import FoundationDemo from "./FoundationDemo";
import MissionLab from "./MissionLab";
import {missionBatch01} from "./missionBatch01";
import {demoForLesson,quizDemoForLesson} from "./registry";
import AnimatedTraceQuiz from "./AnimatedTraceQuiz";

/** Loaded only in explicitly enabled curriculum review environments. */
export default function FoundationLabSlot({lessonSlug,preferredLanguage,animatedQuiz=false,gameMission=false}:{lessonSlug:string;preferredLanguage:string;animatedQuiz?:boolean;gameMission?:boolean}){
 const lab=animatedQuiz?quizDemoForLesson(lessonSlug):demoForLesson(lessonSlug);
 const batch=Object.prototype.hasOwnProperty.call(missionBatch01,lessonSlug)?missionBatch01[lessonSlug]:undefined;
 if(gameMission&&lab&&batch)return <MissionLab key={lessonSlug+":"+lab.id} demo={lab} domain={batch.domain}/>;
 return lab?.quizScene?<AnimatedTraceQuiz key={lessonSlug+":"+lab.id} demo={lab}/>:lab?<FoundationDemo key={lessonSlug+":"+lab.id+":"+preferredLanguage} demo={lab} preferredLanguage={preferredLanguage}/>:null;
}
