export const cameraKeys=[
 {x:-6.2,y:6.4,z:12.8,tx:-10,ty:1.9,tz:0},
 {x:4.5,y:5.2,z:10.6,tx:0,ty:2.1,tz:0},
 {x:13.3,y:6.7,z:11.4,tx:10,ty:2.6,tz:0},
] as const;
export function clampProgress(progress:number){return Math.max(0,Math.min(2,Number.isFinite(progress)?progress:0))}
const lerp=(a:number,b:number,t:number)=>a+(b-a)*t;
export function sampleCamera(progress:number,aspect=1,intro=1){
 const p=clampProgress(progress),i=Math.min(1,Math.floor(p)),t=p-i;
 const a=cameraKeys[i],b=cameraKeys[i+1];
 const tx=lerp(a.tx,b.tx,t),ty=lerp(a.ty,b.ty,t),tz=lerp(a.tz,b.tz,t);
 const framing=Math.max(1,1/Math.max(.65,Number.isFinite(aspect)?aspect:1));
 const arrival=(1-Math.max(0,Math.min(1,Number.isFinite(intro)?intro:1)))*Math.max(0,1-p*3);
 return {
  x:tx+(lerp(a.x,b.x,t)-tx)*framing+2.8*arrival,
  y:ty+(lerp(a.y,b.y,t)-ty)*framing+1.4*arrival,
  z:tz+(lerp(a.z,b.z,t)-tz)*framing+3.5*arrival,
  tx,ty,tz
 };
}
export function sampleTraveller(progress:number){
 const p=clampProgress(progress);
 return {x:-10+10*p,y:.22+Math.abs(Math.sin(p*Math.PI*12))*.065,z:2.2*Math.cos(p*Math.PI)**2,rotation:p*Math.PI*.55};
}
