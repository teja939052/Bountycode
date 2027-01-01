import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source identity: kinetic.quant.007.v1, aptitude.successive_percentage.
 * Its source example is 100, +20%, then −20% = 96. Adding the rates to zero
 * is the stated misconception; the existing `percent` engine applies each
 * multiplier to the amount left by the previous step.
 */
export const successivePercentageLessonId="kinetic.quant.007.v1" as const;

export const successivePercentageProfile={
  engine:"percent",
  title:"Apply each percentage to the changing amount",
  predictionLabel:"Predict the final amount",
  resultLabel:"Final amount",
  fields:[
    {key:"base",label:"Starting amount",initial:"100",help:"The first change is applied to this amount."},
    {key:"rates",label:"Successive percentage changes",initial:"20,-20",help:"Enter changes in order. A decrease is negative. Adding the rates can miss the effect of applying each change to a different current amount."},
  ],
} satisfies TeachingCapabilityProfile;

export const successivePercentageExperiments:Readonly<Record<typeof successivePercentageLessonId,TeachingCapabilityProfile>>=Object.freeze({
  [successivePercentageLessonId]:successivePercentageProfile,
});
