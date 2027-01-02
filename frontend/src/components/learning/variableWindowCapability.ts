import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

// Exact unreviewed source: nonnegative sum-bounded longest window.
export const shortestPositiveWindowLessonId="kinetic.dsa.pattern.sliding-window.08.v3" as const;
export const variableWindowLessonId="kinetic.dsa.pattern.sliding-window.07.v3" as const;
export const variableWindowProfile={
  engine:"variableWindow",title:"Expand and shrink a sum-bounded window",
  predictionLabel:"Predict the longest valid window length",resultLabel:"Longest valid window length",
  fields:[
    {key:"values",label:"Nonnegative values",initial:"2,1,3,1,1",help:"Enter 1–32 nonnegative whole numbers, each at most 10000."},
    {key:"k",label:"Maximum allowed sum",initial:"5",help:"Enter a whole-number limit from 0 to 100000."},
  ],
} satisfies TeachingCapabilityProfile;
export const variableWindowExperiments:Readonly<Record<string,TeachingCapabilityProfile>>=Object.freeze({
  [variableWindowLessonId]:variableWindowProfile,
  [shortestPositiveWindowLessonId]:{
    engine:"shortestPositiveWindow",title:"Find the shortest positive-sum window",
    predictionLabel:"Predict the shortest valid window length",resultLabel:"Shortest valid window length",
    fields:[
      {key:"values",label:"Positive values",initial:"2,3,1,2,4,3",help:"Enter 1–32 positive whole numbers, each at most 10000."},
      {key:"target",label:"Minimum required sum",initial:"7",help:"Enter a whole-number target from 1 to 100000."},
    ],
  },
});
