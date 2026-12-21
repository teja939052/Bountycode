export type DryCell={label:string;value:string};
export type DryFrame={caption:string;sourceLine?:number;layout:"array"|"flow"|"relation"|"timeline"|"passage";cells:DryCell[];visual?:import("../components/learning/foundation-labs/contracts").LabVisual};
export type DryRun={title:string;source?:{language:string;code:string};scenarios:{label:string;frames:DryFrame[]}[];complexity:{time:string;space:string;assumptions:string}|null};
export function reviewedRun(raw:unknown):DryRun|null;
export function labRuns(raw:unknown):DryRun|null;
export function dryRunTable(frames:{caption:string;cells:DryCell[]}[]):{columns:string[];rows:{index:number;caption:string;values:(string|null)[]}[]};
export function reviewedVisualRun(raw:unknown):DryRun|null;
