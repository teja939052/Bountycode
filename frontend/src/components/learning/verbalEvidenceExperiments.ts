import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";
function claim(engine:string,title:string,passage:string,options:string,classes:string):TeachingCapabilityProfile{
 return {engine,title,predictionLabel:`Predict the classification: ${classes}`,resultLabel:"Claim classification",
 fields:[{key:"claim",label:"Claim to inspect",initial:"A",help:`${passage} Choose ${options}`}]};
}
function ordering(engine:string,title:string,sentences:string,initial:string):TeachingCapabilityProfile{
 return {engine,title,predictionLabel:"Predict how many declared reference/transition dependencies this order breaks",resultLabel:"Broken dependencies",
 fields:[{key:"order",label:"Proposed sentence order",initial,help:`${sentences} Enter every label exactly once, separated by commas.`}]};
}
/** Exact existing source examples; variant claims and messages are controlled formative contrasts. */
export const verbalEvidenceExperiments={
 "kinetic.expansion01.verbal.024.v1":claim("pilotClaimEvidence","Separate a pilot observation from a recommendation",
  "In a 20-person pilot, average completion time fell from 12 to 10 minutes. The author recommends another trial before rollout.",
  "A: average time fell from 12 to 10 minutes in this pilot; B: another trial is recommended; C: every future participant will finish in 10 minutes; D: the pilot proves the change caused the reduction.",
  "evidence, recommendation, or unsupported"),
 "kinetic.verbal.extension.056.v3":claim("explicitClaimEvidence","Separate stated information from inference",
  "Lab closes at five.","A: it closes at five; B: on the same clock cycle, closing time is one hour before six; C: the lab opens at nine.",
  "stated, inferred, or unsupported"),
 "kinetic.verbal.extension.057.v3":claim("centralClaimEvidence","Identify the central claim and supporting details",
  "Trees cool streets. Shade reduces heat and leaves release water.",
  "A: trees cool streets; B: shade reduces heat; C: leaves release water; D: only shade can cool streets.",
  "central claim, supporting detail, or unsupported"),
 "kinetic.verbal.extension.058.v3":claim("qualifierClaimEvidence","Keep the scope of a qualified claim",
  "Some students prefer online lessons.","A: at least one student prefers them; B: all students prefer them; C: none prefers them; D: most students prefer them.",
  "entailed, not established, or contradicted"),
 "kinetic.verbal.017.v1":ordering("prototypeParagraphOrder","Order a prototype failure and response",
  "A: A team built a prototype. B: It failed under heavy traffic. C: Therefore, the team added caching.","A,B,C"),
 "kinetic.verbal.extension.061.v3":ordering("serverParagraphOrder","Introduce the server before its pronoun",
  "A: A new server arrived. B: It was installed.","A,B"),
 "kinetic.verbal.extension.062.v3":ordering("temporalParagraphOrder","Follow an explicit temporal marker",
  "A: Team drafted a plan. B: Then it reviewed the plan.","A,B"),
 "kinetic.verbal.extension.079.v3":ordering("exampleParagraphOrder","Place the general claim before its illustration",
  "A: Caches avoid repeated work. B: For example, a browser stores images.","A,B"),
 "kinetic.expansion02.verbal.019.v1":{
  engine:"uncertaintyUpdate",title:"Communicate a known issue and a timed next action without inventing a cause",
  predictionLabel:"Predict how many of the three communication criteria need revision",
  resultLabel:"Criteria needing revision",
  fields:[
   {key:"status",label:"Confirmed status sentence",initial:"A",help:"A release test fails only in staging. A: Staging checkout is failing. B: The release is ready. C: Something went wrong."},
   {key:"cause",label:"Cause/investigation sentence",initial:"A",help:"Root cause is not yet known. A: Investigation is ongoing. B: The database caused it. C: The cause is definitely fixed."},
   {key:"next",label:"Next-step sentence",initial:"A",help:"A: Next update at 4 PM. B: More news eventually. C: No further update is planned."},
  ],
 },
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
