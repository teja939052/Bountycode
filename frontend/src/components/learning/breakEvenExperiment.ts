import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source binding: kinetic.expansion01.quant.022.v1. */
export const breakEvenLessonId="kinetic.expansion01.quant.022.v1" as const;

export const breakEvenProfile={
  engine:"breakEven",
  title:"Compare break-even sales across two plans",
  predictionLabel:"Predict break-even units [Plan A, Plan B]; use null if impossible",
  predictionProjection:"break-even-units",
  resultLabel:"Break-even units by plan",
  fields:[
    {key:"fixedA",label:"Plan A fixed cost",initial:"900",help:"Enter a nonnegative whole fixed cost. The authored worked example uses 900."},
    {key:"variableA",label:"Plan A variable cost per unit",initial:"20",help:"Enter the per-unit variable cost. Plan A contribution is price minus this amount."},
    {key:"priceA",label:"Plan A selling price per unit",initial:"50",help:"Price must exceed variable cost for positive fixed costs to have a finite break-even volume."},
    {key:"fixedB",label:"Plan B fixed cost",initial:"500",help:"Enter a second plan’s nonnegative whole fixed cost."},
    {key:"variableB",label:"Plan B variable cost per unit",initial:"20",help:"Enter the second plan’s per-unit variable cost."},
    {key:"priceB",label:"Plan B selling price per unit",initial:"45",help:"Plan B is compared using its own contribution and fixed cost."},
  ],
} satisfies TeachingCapabilityProfile;

export const breakEvenExperiments:Readonly<Record<typeof breakEvenLessonId,TeachingCapabilityProfile>>=Object.freeze({
  [breakEvenLessonId]:breakEvenProfile,
});
