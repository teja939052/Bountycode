/** Pure geometry and deterministic motion. Never executes a lesson or owns a clock. */
export type Point={x:number;y:number};
export type CellBox={id:string;x:number;y:number;width:number;height:number};
export type LayoutItem={id:string;bytes?:number};
export const SPRING=Object.freeze({stiffness:380,damping:28,mass:.8});
export const clamp01=(n:number)=>Number.isFinite(n)?Math.max(0,Math.min(1,n)):0;
export function phaseBetween(p:number,start:number,end:number){return clamp01((p-start)/Math.max(.00001,end-start))}
const {stiffness,damping,mass}=SPRING;
const decay=damping/(2*mass),frequency=Math.sqrt(stiffness/mass-decay*decay);
const response=(t:number)=>1-Math.exp(-decay*t)*(Math.cos(frequency*t)+decay/frequency*Math.sin(frequency*t));
/** Analytic underdamped spring sampled at a fixed duration. Endpoints pinned for reversible seeks. */
export function springProgress(p:number){const t=clamp01(p);return t===0?0:t===1?1:response(t*.48)/response(.48)}
export function easeOut(p:number){const t=clamp01(p);return 1-(1-t)**3}
export function mix(a:Point,b:Point,t:number):Point{return {x:a.x+(b.x-a.x)*t,y:a.y+(b.y-a.y)*t}}
export function arcControl(a:Point,b:Point):Point{const distance=Math.hypot(b.x-a.x,b.y-a.y);return {x:(a.x+b.x)/2,y:Math.min(a.y,b.y)-Math.min(35,distance*.18)}}
export function arcPoint(a:Point,b:Point,p:number):Point{
 const t=clamp01(springProgress(p)),c=arcControl(a,b),u=1-t;
 return {x:u*u*a.x+2*u*t*c.x+t*t*b.x,y:u*u*a.y+2*u*t*c.y+t*t*b.y};
}
export function pointerPose(a:Point,b:Point,p:number){
 const t=clamp01(p),x=clamp01(springProgress(t)),position=mix(a,b,x);
 const velocity=(springProgress(Math.min(1,t+.005))-springProgress(Math.max(0,t-.005)))/.01;
 return {...position,tilt:t===0||t===1?0:Math.max(-9,Math.min(9,velocity*Math.sign(b.x-a.x)*2))};
}
export const center=(b:CellBox):Point=>({x:b.x+b.width/2,y:b.y+b.height/2});
export const upper=(b:CellBox):Point=>({x:b.x+b.width/2,y:b.y});
/** Rows are derived from actual viewport width. Width metadata is optional and only used when authored. */
export function layoutCells(items:readonly LayoutItem[],width:number,top=0){
 const w=Math.max(260,Number.isFinite(width)?width:640),pad=18,gap=10,available=w-2*pad,maxColumns=Math.max(1,Math.floor((available+gap)/106)),boxes:CellBox[]=[];
 const rows=Math.ceil(items.length/maxColumns),height=86,rowGap=43;
 for(let r=0;r<rows;r++){
  const row=items.slice(r*maxColumns,(r+1)*maxColumns),weights=row.map(i=>i.bytes&&i.bytes>0?i.bytes:1),sum=weights.reduce((a,b)=>a+b,0);
  const usable=available-gap*(row.length-1),min=88,extra=Math.max(0,usable-min*row.length);
  const widths=weights.map(n=>Math.min(usable,min+extra*n/sum));
  // Keep narrow rows centred instead of stretching a single abstract cell across the screen.
  const bounded=widths.map(n=>Math.min(n,row.length===1?180:Math.max(180,usable/2)));
  let x=(w-bounded.reduce((a,b)=>a+b,0)-gap*(row.length-1))/2;
  row.forEach((item,i)=>{boxes.push({id:item.id,x,y:top+r*(height+rowGap),width:bounded[i],height});x+=bounded[i]+gap});
 }
 return {boxes,height:rows?rows*height+(rows-1)*rowGap:0,width:w};
}
