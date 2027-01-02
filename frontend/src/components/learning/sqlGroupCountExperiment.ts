import type {TeachingCapabilityProfile} from "./teachingCapabilityRegistry";

/** Exact source binding: kinetic.sql.extension.042.v3 (Filter group count).
 * Reuses the existing `sqlGroup` projection, which accumulates grouped row
 * counts and keeps only groups satisfying COUNT(*) >= minCount.
 */
export const sqlGroupCountLessonId="kinetic.sql.extension.042.v3" as const;

export const sqlGroupCountProfile={
  engine:"sqlGroup",
  title:"Filter groups by their row count",
  predictionLabel:"Predict surviving group IDs in input order (e.g. [1, 3])",
  predictionProjection:"group-keys",
  resultLabel:"Groups that pass the count condition",
  fields:[
    {
      key:"rows",
      label:"Numeric group ID and row value",
      initial:"1:10,1:20,2:12,3:8,3:9,3:11",
      help:"Enter numeric-group:value pairs separated by commas. Each input row contributes one to its group's COUNT(*).",
    },
    {
      key:"minCount",
      label:"Minimum rows per group",
      initial:"3",
      help:"HAVING COUNT(*) keeps groups whose row count meets this threshold.",
    },
  ],
} satisfies TeachingCapabilityProfile;

/** Exact source binding: kinetic.sql.extension.043.v3 (Filter group total).
 * The teaching model compares grouped SUM(amount) with a strict threshold;
 * it does not claim to execute the source lesson's SQL.
 */
export const sqlGroupTotalLessonId="kinetic.sql.extension.043.v3" as const;

export const sqlGroupTotalProfile={
  engine:"sqlGroup",
  title:"Filter groups by total purchase amount",
  predictionLabel:"Predict customer IDs with totals over the threshold (e.g. [1, 2])",
  predictionProjection:"group-keys",
  resultLabel:"Customer groups above the total threshold",
  fields:[
    {
      key:"rows",
      label:"Customer ID and purchase amount",
      initial:"1:650,1:500,2:1000,2:100,3:400",
      help:"Enter customer-ID:amount pairs separated by commas. Each pair is one purchase.",
    },
    {
      key:"sumThreshold",
      label:"Strict total purchase threshold",
      initial:"1000",
      help:"HAVING SUM(amount) > threshold excludes a customer whose total equals the threshold.",
    },
  ],
} satisfies TeachingCapabilityProfile;

export const sqlGroupCountExperiments:Readonly<Record<string,TeachingCapabilityProfile>>=Object.freeze({
  [sqlGroupCountLessonId]:sqlGroupCountProfile,
  [sqlGroupTotalLessonId]:sqlGroupTotalProfile,
});
