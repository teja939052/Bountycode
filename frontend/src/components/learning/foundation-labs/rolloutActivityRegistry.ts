import type {Demo} from "./rolloutActivityModel";
import {rolloutQuantLabs} from "./rolloutQuantLabs";
import {rolloutReasoningLabs} from "./rolloutReasoningLabs";
import {rolloutSqlLabs,rolloutDbmsLabs,rolloutOsLabs,rolloutCnLabs,rolloutOopLabs} from "./rolloutSystemsLabs";
import {rolloutVerbalLabs,rolloutHrLabs} from "./rolloutTextLabs";
export const rolloutActivities=[...rolloutQuantLabs,...rolloutReasoningLabs,...rolloutSqlLabs,...rolloutDbmsLabs,...rolloutOsLabs,...rolloutCnLabs,...rolloutOopLabs,...rolloutVerbalLabs,...rolloutHrLabs];
export const rolloutActivityModels:Readonly<Record<string,Demo>>=Object.fromEntries(rolloutActivities.map(d=>[d.id,d]));
