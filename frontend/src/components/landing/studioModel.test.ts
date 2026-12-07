import { describe, expect, it } from "vitest";
import { examples, languages, sampleSession } from "./studioModel";
describe("landing studio examples",()=>{
 it("allocates exactly the available study time",()=>{
  for(let minutes=15;minutes<=90;minutes+=15){
   const items=sampleSession(minutes);
   expect(items.reduce((sum,item)=>sum+item.minutes,0)).toBe(minutes);
   expect(items.every(item=>item.minutes>0)).toBe(true);
  }
 });
 it("provides a distinct code example for all four language choices",()=>{
  expect(Object.keys(examples)).toEqual([...languages]);
  expect(new Set(Object.values(examples)).size).toBe(4);
 });
});
