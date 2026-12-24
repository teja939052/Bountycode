export const LANGUAGES = ["c","cpp","python","java"] as const;
export type Language = typeof LANGUAGES[number];
export const LANGUAGE_LABELS: Record<Language,string>={c:"C",cpp:"C++",python:"Python",java:"Java"};
export function selectLanguage(value:string):Language {return LANGUAGES.includes(value as Language)?value as Language:"python";}
export type Control = {key:string;label:string;min:number;max:number;step?:number;initial:number};
export type NetworkNode = {id:string;label:string;x:number;y:number;status?:"idle"|"active"|"checked"|"match"};
export type NetworkEdge = {from:string;to:string};
export type LabVisual = {kind:"network";nodes:NetworkNode[];edges:NetworkEdge[];directed:boolean} | {kind:"bars";bars:{label:string;value:number}[]} | {kind:"coordinates";x:number;y:number;extent:number} | {kind:"clock";hour:number;minute:number} | {kind:"shape";shape:"rectangle"|"triangle"|"cube";width:number;height:number};
export type Frame = {layout?:"flow"|"array"|"relation"|"timeline"|"passage";title:string; narration:string; cells:{label:string;value:string;active?:boolean;status?:"idle"|"active"|"checked"|"match"}[]; output?:string;visual?:LabVisual};
export type Comparison = {unit:string;assumption:string;methods:{name:string;cost:string;frames:Frame[]}[]};
export type Demo = {compare?:(values:Record<string,number>)=>Comparison;id:string;title:string;purpose:string;controls:Control[];trace:(values:Record<string,number>)=>Frame[];code?:(values:Record<string,number>,language:Language)=>string;shortcut:string;trap:string};
export function initialValues(demo:Demo){return Object.fromEntries(demo.controls.map(c=>[c.key,c.initial]));}
export function updateControl(demo:Demo, values:Record<string,number>,key:string,input:number){
 const c=demo.controls.find(x=>x.key===key);if(!c||!Number.isFinite(input))return values;
 const n=Math.min(c.max,Math.max(c.min,input));
 const step=c.step??1;const snapped=Math.min(c.max,Math.max(c.min,c.min+Math.round((n-c.min)/step)*step));
 return {...values,[key]:snapped};
}
