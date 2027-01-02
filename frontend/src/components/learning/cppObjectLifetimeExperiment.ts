import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source identity: kinetic.cpp.001.v1, cpp.object_lifetime.
 * Source: int x=3,y=8; int& r=x; r=y;. Assignment changes x through r;
 * it does not rebind r. The same bounded engine also models RAII scope exit.
 */
export const cppReferenceLessonId="kinetic.cpp.001.v1" as const;

export const cppReferenceProfile={
  engine:"cppObjectLifetime",
  title:"An lvalue reference stays bound to its object",
  predictionLabel:"Predict x after the assignment through r",
  resultLabel:"Value of x",
  fields:[
    {key:"mode",label:"C++ lifetime model",initial:"reference",help:"This scene traces an lvalue reference and assignment through its alias."},
    {key:"objects",label:"Value objects and initial values",initial:"x:3,y:8",help:"Enter distinct object:value pairs, separated by commas."},
    {key:"reference",label:"Reference name",initial:"r",help:"A reference needs a distinct valid C++ identifier."},
    {key:"bind",label:"Object bound during initialization",initial:"x",help:"Reference initialization binds to one listed object."},
    {key:"assignFrom",label:"Object whose value is assigned through the reference",initial:"y",help:"The assignment copies this object's current value into the referred object."},
  ],
} satisfies TeachingCapabilityProfile;

export const cppObjectLifetimeExperiments:Readonly<Record<string,TeachingCapabilityProfile>>=Object.freeze({
  "kinetic.cpp.047.v1": {engine:"cppVectorReserve",title:"When vector reserve invalidates an iterator",predictionLabel:"Predict valid or invalidated",resultLabel:"Iterator after reserve",fields:[{key:"request",label:"Requested capacity",initial:"exceed",help:"Enter exceed for capacity + 1 or equal for the current capacity."}]},
  [cppReferenceLessonId]:cppReferenceProfile,
});
