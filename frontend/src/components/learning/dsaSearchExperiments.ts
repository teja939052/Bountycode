import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

// Exact unreviewed source examples; the shared runtime's teaching results are
// never assessment authority. Lower bound differs from the any-match engine.
export const firstOccurrenceLessonId="kinetic.dsa.pattern.binary-search.03.v3";
export const recursiveSearchLessonId="kinetic.dsa.pattern.recursion.06.v3";
export const dsaSearchExperiments:Readonly<Record<string,TeachingCapabilityProfile>>=Object.freeze({
 [firstOccurrenceLessonId]:{
  engine:"firstOccurrenceComparison",title:"Compare forward scan with first-occurrence binary search",
  predictionLabel:"Predict the first matching index (−1 if absent)",resultLabel:"First matching index",
  fields:[
   {key:"values",label:"Sorted values",initial:"1,2,2,2,6",help:"Enter 0–32 whole numbers in nondecreasing order, each between −10000 and 10000. Blank means empty."},
   {key:"target",label:"Target",initial:"2",help:"Enter a whole number between −100000 and 100000."},
  ],
 },
 [recursiveSearchLessonId]:{
  engine:"recursiveSearchComparison",title:"Compare iterative search and recursive call depth",
  predictionLabel:"Predict the first matching index (−1 if absent)",resultLabel:"First matching index",
  fields:[
   {key:"values",label:"Values in order",initial:"5,2,2",help:"Enter 0–32 whole numbers between −10000 and 10000. Blank means empty."},
   {key:"target",label:"Target",initial:"2",help:"Enter a whole number between −100000 and 100000."},
  ],
 },
});
