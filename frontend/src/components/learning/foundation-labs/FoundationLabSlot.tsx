import FoundationDemo from "./FoundationDemo";
import EvidenceTraceRenderer from "./EvidenceTraceRenderer";
import {demoForLesson} from "./registry";
import {slidingWindowMaxSumTrace} from "./slidingWindowEvidence";

const authoredTraces:Readonly<Record<string,typeof slidingWindowMaxSumTrace>>={
 "dsa.sliding_window.max_sum.01":slidingWindowMaxSumTrace,
};

/** Loaded only in explicitly enabled curriculum review environments. */
export default function FoundationLabSlot({lessonSlug,preferredLanguage}:{lessonSlug:string;preferredLanguage:string}){
 const trace=authoredTraces[lessonSlug];
 if(trace)return <EvidenceTraceRenderer trace={trace}/>;
 const lab=demoForLesson(lessonSlug);
 return lab?<FoundationDemo key={lessonSlug+":"+lab.id+":"+preferredLanguage} demo={lab} preferredLanguage={preferredLanguage}/>:null;
}
