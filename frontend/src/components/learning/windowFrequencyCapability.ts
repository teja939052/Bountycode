import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

// These unreviewed sources use different algorithms and result contracts.
export const frequencyWindowLessonId="kinetic.dsa.pattern.sliding-window.04.v3";
export const frequencyWindowTransferLessonId="kinetic.dsa.pattern.sliding-window.14.v5";
export const signedWindowLessonId="kinetic.dsa.pattern.sliding-window.12.v3";
export const windowFrequencyExperiments:Readonly<Record<string,TeachingCapabilityProfile>>=Object.freeze({
 [frequencyWindowLessonId]:{
  engine:"frequencyWindow",title:"Track the frequencies inside each fixed window",
  predictionLabel:"Predict distinct counts for each complete window (comma-separated)",
  resultLabel:"Distinct counts",
  fields:[
   {key:"values",label:"Values in order",initial:"1,1,2,3",help:"Enter 1–32 whole numbers between -10000 and 10000."},
   {key:"k",label:"Window length",initial:"3",help:"Choose a length from 1 through the number of values."},
  ],
 },
 [frequencyWindowTransferLessonId]:{
  engine:"frequencyWindow",title:"Compare distinct counts as a fixed window moves",
  predictionLabel:"Predict distinct counts for each complete window (comma-separated)",
  resultLabel:"Distinct counts",
  fields:[
   {key:"values",label:"Values in order",initial:"1,2,1,3,2",help:"Enter 1–32 whole numbers between -10000 and 10000."},
   {key:"k",label:"Window length",initial:"3",help:"Choose a length from 1 through the number of values."},
  ],
 },
 [signedWindowLessonId]:{
  engine:"signedWindowComparison",title:"Compare a window rule with signed exhaustive search",
  predictionLabel:"Predict the two best lengths: nonnegative-only rule, exhaustive search",
  resultLabel:"Rule and exhaustive lengths",
  fields:[
   {key:"values",label:"Signed values",initial:"5,-4",help:"Enter 1–32 whole numbers between -10000 and 10000."},
   {key:"k",label:"Maximum allowed sum",initial:"2",help:"Enter a whole-number limit from -100000 to 100000."},
  ],
 },
});
