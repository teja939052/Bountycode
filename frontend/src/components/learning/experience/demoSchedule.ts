import {lessons,languages,restoreState,initialState,type Language} from "./journeyDemoModel";
export const DEMO_STORAGE="bountycode:journey-demo:v1";
const minutes=[7,7,9,8,10,7,8,9];
export function samplePlan(budget:number,done:number[]){
 const available=Number.isFinite(budget)?Math.max(0,Math.min(720,Math.floor(budget))):0;
 let remaining=available;
 const missions:{id:string;title:string;minutes:number;index:number}[]=[];
 // Preserve the teaching sequence. Never reserve or award real evidence.
 for(let i=0;i<lessons.length;i++){if(done.includes(i))continue;if(minutes[i]>remaining)break;missions.push({id:lessons[i].id,title:lessons[i].title,minutes:minutes[i],index:i});remaining-=minutes[i]}
 return {missions,planned:available-remaining,remaining};
}
export function readSampleState(){try{return restoreState(JSON.parse(sessionStorage.getItem(DEMO_STORAGE)||"null"))}catch{return {...initialState,done:[]}}}
export function sampleDestination(index:number,language:string){
 const lang=languages.includes(language as Language)?language:"python";
 return "/demo/journey?concept="+encodeURIComponent(lessons[index]?.id??lessons[0].id)+"&lang="+encodeURIComponent(lang);
}
