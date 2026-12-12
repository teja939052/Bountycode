export const LANGUAGES = ["c","cpp","python","java"] as const;
export type Language = typeof LANGUAGES[number];
export const LANGUAGE_LABELS: Record<Language,string>={c:"C",cpp:"C++",python:"Python",java:"Java"};
export function selectLanguage(value:string):Language {return LANGUAGES.includes(value as Language)?value as Language:"python";}
export type Control = {key:string;label:string;min:number;max:number;step?:number;initial:number};
export type VisualTarget = {kind:"cell"|"branch";target:string;choice:string};
export type Prediction = {visualTargets?:VisualTarget[];prompt:string;choices:string[];correct:string;why:string;misconception:string;target:string;source?:string;operation:"write"|"copy"|"calculate"|"branch"|"visit"|"skip"|"stop"};
export type Frame = {codeState?:import("../../visual-primitives/focusModel").CodeState;focus?:import("../../visual-primitives/focusModel").FocusState;title:string; narration:string; cells:{label:string;value:string;address?:string;bytes?:number;active?:boolean;status?:"idle"|"active"|"checked"|"match"}[]; output?:string;prediction?:Prediction};
export type Demo = {sourceCode?:{language:string;lines:readonly string[]};id:string;title:string;purpose:string;controls:Control[];trace:(values:Record<string,number>)=>Frame[];code?:(values:Record<string,number>,language:Language)=>string;shortcut:string;trap:string;quizScene?:"memory"|"gate"|"track"|"total"|"accumulator"|"binary-search"};
export function initialValues(demo:Demo){return Object.fromEntries(demo.controls.map(c=>[c.key,c.initial]));}
export function updateControl(demo:Demo, values:Record<string,number>,key:string,input:number){
 const c=demo.controls.find(x=>x.key===key);if(!c||!Number.isFinite(input))return values;
 const n=Math.min(c.max,Math.max(c.min,input));
 const step=c.step??1;const snapped=Math.min(c.max,Math.max(c.min,c.min+Math.round((n-c.min)/step)*step));
 return {...values,[key]:snapped};
}
