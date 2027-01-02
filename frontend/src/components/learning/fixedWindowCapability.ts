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

export const fixedWindowExperiments:Readonly<Record<typeof fixedWindowLessonId,TeachingCapabilityProfile>>=Object.freeze({
  [fixedWindowLessonId]:fixedWindowProfile,
});
