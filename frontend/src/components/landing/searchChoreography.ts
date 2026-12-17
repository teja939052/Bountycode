import {compare,initialSearch,shelf,type SearchState} from "./launchModel";

export const STORY_TARGET=77;
export const storyStates:readonly SearchState[]=(()=>{
 const states=[initialSearch()];
 while(!states[states.length-1].finished&&states.length<=shelf.length)
  states.push(compare(STORY_TARGET,states[states.length-1]));
 return states;
})();
export const storyLast=storyStates.length-1;
export function storyCopy(index:number){
 const s=storyStates[index]??storyStates[0];
 if(s.mid===null)return {title:"Start with twelve values.",copy:"The array is sorted. Instead of checking every number, compare its middle value.",detail:"12 candidates"};
 const v=shelf[s.mid];
 if(s.found)return {title:"Found it: 77.",copy:"One candidate remains. Four comparisons found the target at index 9.",detail:"77 = 77"};
 const n=s.hi-s.lo+1;
 return {title:v<STORY_TARGET?"Discard the lower values.":"Discard the higher values.",copy:v+" is "+(v<STORY_TARGET?"smaller":"larger")+" than 77. Keep "+n+" "+(n===1?"candidate":"candidates")+" in the sorted range.",detail:v+(v<STORY_TARGET?" < ":" > ")+"77"};
}
export type StoryTile={x:number;y:number;scale:number;tone:"active"|"archive"|"compared"|"found"};
export function storyPose(step:number,index:number):StoryTile{
 const s=storyStates[step],active=index>=s.lo&&index<=s.hi;
 if(!active)return {x:25+48*index,y:215,scale:.54,tone:index===s.mid?"compared":"archive"};
 const n=s.hi-s.lo+1,j=index-s.lo,row=Math.floor(j/6),count=Math.min(6,n-row*6);
 const x=(620-(count*88-10))/2+88*(j%6);
 const y=n>6?43+62*row:86;
 return {x,y,scale:1,tone:s.found&&index===s.mid?"found":"active"};
}
export function storyFrame(progress:number,index:number):StoryTile{
 const p=Math.min(storyLast,Math.max(0,Number.isFinite(progress)?progress:0));
 const a=Math.floor(p),b=Math.min(storyLast,a+1),u=p-a,t=u*u*(3-2*u);
 const x=storyPose(a,index),y=storyPose(b,index),mix=(a:number,b:number)=>a+(b-a)*t;
 return {x:mix(x.x,y.x),y:mix(x.y,y.y),scale:mix(x.scale,y.scale),tone:u<.5?x.tone:y.tone};
}
