/** Pure, deterministic camera choreography. A scroll position is a frame, not a command. */
export const FILM_DURATION=3.2;
export const DESKTOP_MOTION="(min-width: 1000px) and (min-height: 700px) and (prefers-reduced-motion: no-preference) and (pointer: fine), (min-width: 1000px) and (min-height: 700px) and (prefers-reduced-motion: no-preference) and (pointer: none)";
export const FINE_MOTION="(hover: hover) and (pointer: fine) and (prefers-reduced-motion: no-preference)";
export const clamp=(v:number,lo=0,hi=1)=>Math.min(hi,Math.max(lo,Number.isFinite(v)?v:lo));
const lerp=(a:number,b:number,t:number)=>a+(b-a)*t;
const smooth=(t:number)=>{const x=clamp(t);return x*x*(3-2*x)};
const keys=[
 {azimuth:.32,elevation:.20,radius:10.8,roll:-.04,rotation:-.38,spread:1.36,scale:1,light:0},
 {azimuth:1.05,elevation:.08,radius:9.1,roll:.09,rotation:.40,spread:.45,scale:1.05,light:1},
 {azimuth:2.05,elevation:.40,radius:10.3,roll:-.08,rotation:1.12,spread:0,scale:1,light:2},
 {azimuth:2.5,elevation:.22,radius:11.4,roll:0,rotation:1.35,spread:0,scale:.94,light:2.5},
] as const;
export function sampleFilm(progress:number,aspect=1,arrival=1){
 const p=clamp(progress,0,3),i=Math.min(2,Math.floor(p)),t=smooth(p-i);
 const a=keys[i],b=keys[i+1];
 const azimuth=lerp(a.azimuth,b.azimuth,t),elevation=lerp(a.elevation,b.elevation,t);
 const framing=Math.max(1,1/Math.max(.65,Number.isFinite(aspect)?aspect:1));
 const radius=(lerp(a.radius,b.radius,t)+2.2*(1-clamp(arrival))*Math.max(0,1-p))*framing;
 return {x:Math.sin(azimuth)*Math.cos(elevation)*radius,y:Math.sin(elevation)*radius,z:Math.cos(azimuth)*Math.cos(elevation)*radius,
  roll:lerp(a.roll,b.roll,t),rotation:lerp(a.rotation,b.rotation,t),spread:lerp(a.spread,b.spread,t),scale:lerp(a.scale,b.scale,t),light:lerp(a.light,b.light,t)};
}
export function sampleSectionProgress(scroll:number){return clamp(scroll)*3}
export function magneticOffset(x:number,y:number,left:number,top:number,width:number,height:number){
 if(width<=0||height<=0||![x,y,left,top,width,height].every(Number.isFinite))return {x:0,y:0};
 return {x:clamp((x-left-width/2)*.16,-12,12),y:clamp((y-top-height/2)*.2,-9,9)};
}
