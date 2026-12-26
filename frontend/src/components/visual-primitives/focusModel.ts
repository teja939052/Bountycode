import {clamp01,easeOut,phaseBetween,springProgress} from "./geometry";
export type FocusState=Readonly<{activeIds:readonly string[];eliminatedIds:readonly string[]}>;
export type CodeState=Readonly<{activeLine:number;badges?:Readonly<Record<string,string>>;tone?:"normal"|"warning"|"error"}>;
const EMPTY:FocusState={activeIds:[],eliminatedIds:[]};
export function focusOpacity(id:string,state:FocusState=EMPTY){return state.activeIds.includes(id)?1:state.eliminatedIds.includes(id) ? .28 : 1}
export function focusAt(id:string,from:FocusState|undefined,to:FocusState|undefined,p:number){
 const a=focusOpacity(id,from),b=focusOpacity(id,to),t=easeOut(phaseBetween(p,.35,.85));
 return a+(b-a)*t;
}
export function ribbonOffset(from:number,to:number,p:number,rowHeight=30){
 return ((from-1)+(to-from)*clamp01(springProgress(phaseBetween(p,.05,.85))))*rowHeight;
}
export type CodeToken={text:string;kind:"plain"|"keyword"|"number"|"comment"|"string"};
const keywords=new Set("def return while if elif else for in int void bool true false const let var break continue class public static new None True False".split(" "));
export function tokenizeLine(line:string,language="Python"):CodeToken[]{
 const isPython=language.toLowerCase()==="python";
 const pattern=isPython?/#.*$|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b\d+(?:\.\d+)?\b|\b[A-Za-z_]\w*\b|\s+|./g:/\/\/.*$|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|\b\d+(?:\.\d+)?\b|\b[A-Za-z_]\w*\b|\s+|./g;
 const pieces=line.match(pattern)??[];
 return pieces.map(text=>({text,kind:(isPython?text.startsWith("#"):text.startsWith("//"))?"comment":text.startsWith('"')||text.startsWith("'")?"string":keywords.has(text)?"keyword":/^\d/.test(text)?"number":"plain"}));
}
