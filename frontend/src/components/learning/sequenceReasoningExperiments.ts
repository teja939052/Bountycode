import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Source examples; both assume an explicitly selected rule, not arbitrary next-term uniqueness. */
export const sequenceReasoningExperiments={
  "kinetic.reasoning.extension.026.v3":{
    engine:"constantSecondDifferences",title:"Track how consecutive differences change",
    predictionLabel:"Predict the next term under constant second differences, or enter Rule fails",
    resultLabel:"Conditional continuation",
    fields:[{key:"values",label:"Known terms",initial:"1,3,7,13,21",help:"Enter 4–12 comma-separated whole terms. Change a term to test whether the assumed second difference still holds."}],
  },
  "kinetic.reasoning.extension.027.v3":{
    engine:"interleavedArithmetic",title:"Trace odd and even positions separately",
    predictionLabel:"Predict the next term under two arithmetic tracks, or enter Rule fails",
    resultLabel:"Conditional continuation",
    fields:[{key:"values",label:"Known terms",initial:"2,7,6,9,10,11",help:"Enter 6–12 comma-separated whole terms. Append a term to change which track must continue; edit one term to break the assumption."}],
  },
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
