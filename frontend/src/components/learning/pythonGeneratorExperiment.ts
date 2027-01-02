import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source binding: kinetic.python.027.v1 (python.generators).
 * The public scene models the authored two-yield example and contrasts its
 * suspended iterator with eager list materialization. */
export const pythonGeneratorLessonId="kinetic.python.027.v1" as const;

export const pythonGeneratorProfile={
  engine:"pythonGenerator",
  title:"Resume a generator at each yield",
  predictionLabel:"Predict the last requested value, StopIteration, or No requests",
  predictionProjection:"last-iterator-request",
  resultLabel:"Iterator trace",
  fields:[
    {key:"mode",label:"Evaluation strategy",initial:"generator",help:"Enter generator to suspend at each yield, or list to materialize all values first."},
    {key:"values",label:"Values yielded in order",initial:"4,7",help:"Use up to 32 integer yield values, separated by commas. The authored example yields 4 and then 7."},
    {key:"requests",label:"next() requests",initial:"3",help:"Choose 0–64 calls. A request after the final yield raises StopIteration; later calls stay exhausted."},
  ],
} satisfies TeachingCapabilityProfile;

export const pythonGeneratorExperiments:Readonly<Record<typeof pythonGeneratorLessonId,TeachingCapabilityProfile>>=Object.freeze({
  [pythonGeneratorLessonId]:pythonGeneratorProfile,
});
