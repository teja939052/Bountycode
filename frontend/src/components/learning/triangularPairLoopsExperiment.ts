import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

// Exact unreviewed I3.1-L2495 source candidate; register through Chat 2.
export const triangularPairLoopsExperiments={
 "kinetic.beginner.loops.19.v1":{
  engine:"triangularPairLoops",title:"Dependent inner bounds: visit each pair exactly once",
  predictionLabel:"Predict the number of visited pairs",resultLabel:"Pair visits",
  fields:[
   {key:"n",label:"Number of positions",initial:"4",help:"Enter 0–12. For zero or one position, no distinct pair exists."},
   {key:"mode",label:"Pair policy",initial:"distinct",help:"distinct: i < j; ordered: i ≠ j, preserving reverse order; all: include self-pairs. Compare their row counts and first/last visits."},
  ],
 },
} satisfies Record<string,TeachingCapabilityProfile>;
