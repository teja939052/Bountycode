import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source binding: kinetic.c.005.v1. The authored examples assume an
 * 8-bit unsigned char and a 32-bit int; do not infer host compiler widths. */
export const cIntegerPromotionsLessonId="kinetic.c.005.v1" as const;

export const cIntegerPromotionsProfile={
  engine:"cIntegerPromotions",
  title:"Promote operands before narrowing the result",
  predictionLabel:"Predict promoted sum, then stored value (e.g. [sum, stored])",
  predictionProjection:"promoted-and-stored",
  resultLabel:"Promoted arithmetic and destination value",
  fields:[
    {key:"a",label:"First unsigned char value (0–255)",initial:"250",help:"Enter the value stored in an 8-bit unsigned char before expression evaluation."},
    {key:"b",label:"Second unsigned char value (0–255)",initial:"10",help:"Enter the value stored in a second 8-bit unsigned char before expression evaluation."},
    {key:"destination",label:"Destination type",initial:"unsigned char",help:"Operands promote to 32-bit int. Choose int to keep the sum or unsigned char to convert it modulo 256."},
  ],
} satisfies TeachingCapabilityProfile;

export const cIntegerPromotionsExperiments:Readonly<Record<typeof cIntegerPromotionsLessonId,TeachingCapabilityProfile>>=Object.freeze({
  [cIntegerPromotionsLessonId]:cIntegerPromotionsProfile,
});
