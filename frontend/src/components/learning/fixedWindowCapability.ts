import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source identity: kinetic.dsa.009.v1, dsa.fixed_sliding_window.
 * The source's worked example has three contiguous windows and asks learners
 * to transfer the rolling update to maximum-average score segments.
 */
export const fixedWindowLessonId="kinetic.dsa.009.v1" as const;

export const fixedWindowProfile={
  engine:"fixedWindow",
  title:"Keep a fixed window and compare sums and averages",
  predictionLabel:"Predict the maximum sum for the chosen window length",
  resultLabel:"Maximum window sum",
  fields:[
    {key:"values",label:"Scores in order",initial:"2,5,1,4",help:"Enter up to 32 whole-number scores separated by commas."},
    {key:"k",label:"Window length",initial:"2",help:"Choose a window length from 1 through the number of scores."},
  ],
} satisfies TeachingCapabilityProfile;

// This separate source explicitly teaches rolling sums, negative values and
// the earliest start of a maximum-sum window. It remains a teaching model.
export const rollingWindowLessonId="kinetic.dsa.pattern.sliding-window.02.v3" as const;
export const rollingWindowProfile={
  ...fixedWindowProfile,
  title:"Trace a rolling sum and the earliest best window",
  predictionLabel:"Predict the selected result: sum, or earliest start and sum",
  resultLabel:"Rolling window result",
  predictionFormat:"window-integer",
  fields:[
    {key:"values",label:"Values in order",initial:"2,5,1,7,3",help:"Enter up to 32 whole numbers separated by commas."},
    {key:"k",label:"Window length",initial:"3",help:"Choose a window length from 1 through the number of values."},
    {key:"output",label:"Output contract",initial:"sum",help:"sum for the source example, or start-and-sum for the transfer task (predict index, sum). The earliest index wins ties."},
  ],
} satisfies TeachingCapabilityProfile;
export const minimumFixedWindowLessonId="kinetic.dsa.pattern.sliding-window.15.v5" as const;
export const fixedWindowExperiments:Readonly<Record<string,TeachingCapabilityProfile>>=Object.freeze({
  [fixedWindowLessonId]:fixedWindowProfile,
  [rollingWindowLessonId]:rollingWindowProfile,
  [minimumFixedWindowLessonId]:{
    engine:"minimumFixedWindow",title:"Find the minimum-sum fixed window and choose the tie rule",
    predictionLabel:"Predict the minimum window start and sum (comma-separated)",resultLabel:"Start and sum",
    fields:[
      {key:"values",label:"Values in order",initial:"3,1,2,1,4",help:"Enter 1–32 whole numbers between -10000 and 10000."},
      {key:"k",label:"Window length",initial:"2",help:"Choose a length from 1 through the number of values."},
      {key:"tie",label:"Tie rule",initial:"earliest",help:"Enter earliest or latest."},
    ],
  },
});
