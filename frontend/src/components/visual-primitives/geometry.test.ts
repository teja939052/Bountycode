import {describe,it,expect} from "vitest";
import {arcPoint,layoutCells,pointerPose,springProgress,SPRING} from "./geometry";
describe("visual primitive geometry",()=>{
 it("pins spring endpoints and is deterministic at any seek",()=>{
  expect(SPRING).toEqual({stiffness:380,damping:28,mass:.8});
  expect(springProgress(0)).toBe(0);expect(springProgress(1)).toBe(1);
  for(let i=0;i<=100;i++){const p=i/100;expect(springProgress(p)).toBe(springProgress(p));expect(Number.isFinite(springProgress(p))).toBe(true)}
 });
 it("arc and pointer start and end at exact anchors in both directions",()=>{
  const a={x:25,y:100},b={x:180,y:65};
  expect(arcPoint(a,b,0)).toEqual(a);expect(arcPoint(a,b,1)).toEqual(b);
  expect(arcPoint(b,a,1)).toEqual(a);expect(pointerPose(a,b,0)).toEqual({...a,tilt:0});expect(pointerPose(a,b,1)).toEqual({...b,tilt:0});
 });
 it("wraps tracks without collisions at portrait and desktop widths",()=>{
  for(const width of [260,320,390,640,1000]){
   const {boxes,width:w,height}=layoutCells(Array.from({length:7},(_,i)=>({id:String(i)})),width,65);
   expect(boxes).toHaveLength(7);
   for(const box of boxes){expect(box.x).toBeGreaterThanOrEqual(0);expect(box.x+box.width+8).toBeLessThanOrEqual(w);expect(box.y+box.height).toBeLessThanOrEqual(65+height)}
   for(const a of boxes)for(const b of boxes)if(a.id!==b.id)expect(a.x+a.width<=b.x||b.x+b.width<=a.x||a.y+a.height<=b.y||b.y+b.height<=a.y).toBe(true);
  }
 });
 it("uses authored byte widths instead of fabricating addresses",()=>{
  const {boxes}=layoutCells([{id:"a",bytes:1},{id:"b",bytes:4}],640);expect(boxes[1].width).toBeGreaterThan(boxes[0].width);
 });
});
