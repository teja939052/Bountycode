import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

// Candidate leaf for Chat 2's existing engine + profile registry. Binding is
// to the reviewed-source candidate H3.1-L1827, not release authorization.
export const javaScannerCursorExperiments = {
  "kinetic.java.application.07.v2": {
    engine:"javaScannerCursor",
    title:"Follow Scanner's token and line boundaries",
    predictionLabel:"Predict bracketed output (including spaces), or the exception name",
    resultLabel:"Modeled output or exception",
    fields:[
      {key:"token",label:"Integer token",initial:"3",help:"Try 3, -7, 2147483648, or an invalid token such as abc."},
      {key:"label",label:"Full name or label",initial:"Ada Rao",help:"Preserve spaces; an empty label is permitted on a present line."},
      {key:"layout",label:"Input contract",initial:"following",help:"following: token then label on next line; same: label on token line; missing: only token."},
      {key:"mode",label:"Read sequence",initial:"remainder",help:"remainder: one nextLine after nextInt; next: discard then read the following line."},
      {key:"separator",label:"Line ending",initial:"lf",help:"Enter lf or crlf; either separator is consumed as one logical line ending."},
    ],
  },
} satisfies Record<string,TeachingCapabilityProfile>;
