import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source identity: kinetic.c.001.v1, c.preprocessor.
 * The verified source example has main.c include util.h and call twice(3),
 * while util.c defines twice. This profile teaches declaration visibility,
 * independent object compilation and external-symbol linking in that order.
 */
export const translationUnitLessonId="kinetic.c.001.v1" as const;

export const translationUnitProfile={
  engine:"translationUnits",
  title:"From included declaration to linked definition",
  predictionLabel:"Predict the program build result",
  resultLabel:"Build result",
  fields:[
    {key:"sources",label:"C source files",initial:"main.c,util.c",help:"List the separately compiled .c files, separated by commas."},
    {key:"caller",label:"Source file containing the call",initial:"main.c",help:"The caller must be one of the listed source files."},
    {key:"header",label:"Included header",initial:"util.h",help:"This header is preprocessed into the caller's translation unit."},
    {key:"declarations",label:"Symbols declared by the header",initial:"twice",help:"List function names visible through the header, separated by commas."},
    {key:"calls",label:"External symbols called",initial:"twice",help:"List the function names used by the caller, separated by commas."},
    {key:"definitions",label:"Symbol definitions and source files",initial:"twice@util.c",help:"Use symbol@source.c pairs. A declaration lets the caller compile; an object file must still define each external symbol."},
  ],
} satisfies TeachingCapabilityProfile;

export const translationUnitExperiments:Readonly<Record<typeof translationUnitLessonId,TeachingCapabilityProfile>>=Object.freeze({
  [translationUnitLessonId]:translationUnitProfile,
});
