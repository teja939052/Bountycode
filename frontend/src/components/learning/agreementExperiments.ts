import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact draft lesson bindings; fixed controlled constructions, not free-text grading. */
export const agreementExperiments={
  "kinetic.verbal.extension.021.v3":{
    engine:"interveningAgreement",title:"Find the real subject in an intervening phrase",
    predictionLabel:"Predict is or are for the present-tense sentence",resultLabel:"Verb that agrees",
    fields:[
      {key:"head",label:"The subject head",initial:"box",help:"Choose box or boxes. The sentence is The [head] [phrase] ___ heavy."},
      {key:"modifier",label:"Intervening phrase",initial:"of tools",help:"Choose of tools, near a tool, of parts or near a part; notice whether this changes the main subject."},
    ],
  },
  "kinetic.verbal.extension.022.v3":{
    engine:"eachEveryAgreement",title:"Compare each and every with a plural determiner construction",
    predictionLabel:"Predict has or have",resultLabel:"Verb that agrees",
    fields:[
      {key:"determiner",label:"Subject determiner",initial:"Each",help:"Choose Each, Every or All. The subject uses the corresponding singular or plural noun form."},
      {key:"noun",label:"Count noun (singular form)",initial:"applicant",help:"Choose applicant, candidate or employee. The sentence ends ___ an ID."},
    ],
  },
  "kinetic.verbal.extension.023.v3":{
    engine:"pluralOnlyAgreement",title:"Distinguish plural-only nouns from a pair of them",
    predictionLabel:"Predict is or are",resultLabel:"Verb that agrees",
    fields:[
      {key:"noun",label:"Plural-only noun",initial:"scissors",help:"Choose scissors (___ sharp) or trousers (___ clean)."},
      {key:"construction",label:"Subject construction",initial:"bare",help:"Choose bare, one pair or two pairs. Identify the actual head before agreeing the verb."},
    ],
  },
} satisfies Readonly<Record<string,TeachingCapabilityProfile>>;
