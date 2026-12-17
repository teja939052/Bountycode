import {describe,it,expect} from "vitest";
import {storyStates,storyLast,storyCopy,storyFrame,storyPose} from "./searchChoreography";
import {shelf} from "./launchModel";
describe("Search motion is an exact binary-search trace",()=>{
 it("finds 77 at index 9 after four comparisons",()=>{
  expect(storyStates.map(s=>s.mid===null?null:shelf[s.mid])).toEqual([null,28,62,90,77]);
  expect(storyStates[storyLast]).toMatchObject({found:true,mid:9,count:4});expect(storyCopy(4).detail).toBe("77 = 77");
 });
 it("archives eliminated values and keeps the answer in the active stage",()=>{
  expect(storyPose(0,0).tone).toBe("active");expect(storyPose(1,0).tone).toBe("archive");expect(storyPose(4,9).tone).toBe("found");
  for(let i=0;i<12;i++)if(i!==9)expect(storyPose(4,i).y).toBe(215);
 });
 it("has deterministic reverse seeking, finite coordinates and exact endpoints",()=>{
  for(let i=0;i<12;i++){for(let p=0;p<=4;p+=.01){const a=storyFrame(p,i);expect([a.x,a.y,a.scale].every(Number.isFinite)).toBe(true);expect(a.scale).toBeGreaterThan(0);expect(storyFrame(p,i)).toEqual(a);}
   for(let k=0;k<=4;k++)expect(storyFrame(k,i)).toEqual(storyPose(k,i));
  }
 });
});