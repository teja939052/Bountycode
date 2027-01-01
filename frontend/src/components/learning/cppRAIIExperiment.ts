import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source identity: kinetic.cpp.017.v1, rollout-01-cpp-06.
 * The source's lock_guard example constructs an automatic owner in a scope;
 * the existing C++ lifetime engine projects its destruction and release at
 * the selected scope exit. No real mutex or resource operation is executed.
 */
export const cppRAIILessonId="kinetic.cpp.017.v1" as const;

export const cppRAIIProfile={
  engine:"cppObjectLifetime",
  title:"RAII ties resource release to object lifetime",
  predictionLabel:"Predict how many destructors run at scope exit",
  resultLabel:"Destructors run",
  fields:[
    {key:"mode",label:"C++ lifetime model",initial:"scope",help:"This scene models automatic resource-owning objects in one scope."},
    {key:"resources",label:"Fully constructed resource-owning objects",initial:"guard",help:"List the automatic owners that finish construction in this scope, separated by commas."},
    {key:"exit",label:"How the scope ends",initial:"normal",help:"Enter normal or exception to choose the scope exit being traced."},
  ],
} satisfies TeachingCapabilityProfile;

export const cppRAIIExperiments:Readonly<Record<typeof cppRAIILessonId,TeachingCapabilityProfile>>=Object.freeze({
  [cppRAIILessonId]:cppRAIIProfile,
});
