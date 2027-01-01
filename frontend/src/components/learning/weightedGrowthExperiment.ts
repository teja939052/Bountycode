import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source identity: kinetic.expansion01.quant.021.v1, aptitude.data_interpretation.
 * The source contrasts 100→120 and 400→440: a 12% combined rate, not the
 * unweighted 15% average of the subgroup rates. The existing `weighted`
 * engine accepts rate:starting-baseline pairs and stays formative only.
 */
export const weightedGrowthLessonId="kinetic.expansion01.quant.021.v1" as const;

export const weightedGrowthProfile={
  engine:"weighted",
  title:"Weight growth by each original baseline",
  predictionLabel:"Predict the combined growth rate (%)",
  resultLabel:"Combined growth rate",
  fields:[{
    key:"items",
    label:"Subgroup growth (%) and original baseline",
    initial:"20:100,10:400",
    help:"Enter rate:starting-baseline pairs. Each rate applies to its own original baseline; predict the combined rate before checking.",
  }],
} satisfies TeachingCapabilityProfile;

export const weightedGrowthExperiments:Readonly<Record<typeof weightedGrowthLessonId,TeachingCapabilityProfile>>=Object.freeze({
  [weightedGrowthLessonId]:weightedGrowthProfile,
});
