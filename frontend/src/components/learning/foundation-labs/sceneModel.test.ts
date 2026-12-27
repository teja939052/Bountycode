import {describe,it,expect} from "vitest";
import {branchPath,trackIndex,numericValue,signedBar,lerp} from "./sceneModel";
import {singleIf,ifElse,pretest,breakLab,accumulator} from "./beginnerQuizLabs";
describe("semantic scenes consume actual trace state",()=>{
 it("routes actual true, false and stop branches",()=>{
  for(const [balance,expected] of [[29,"alternate"],[30,"body"],[31,"body"]] as const){const f=singleIf.trace({balance,cost:30})[1];expect(branchPath(f,f.prediction)).toBe(expected)}
  const f=ifElse.trace({marks:29,cut:30})[1];expect(branchPath(f,f.prediction)).toBe("alternate");
  const shared=ifElse.trace({marks:29,cut:30})[2];expect(branchPath(shared,shared.prediction)).toBe("continue");
  const stop=pretest.trace({x:0})[1];expect(branchPath(stop,stop.prediction)).toBe("stop");
 });
 it("uses exact indexed cells and not invented locations",()=>{
  const f=breakLab.trace({target:7});expect(trackIndex(f[1].prediction)).toBe(0);expect(trackIndex(f[2].prediction)).toBe(1);
  const a=accumulator.trace({a:3,b:-4,d:2});expect(trackIndex(a[2].prediction)).toBe(1);expect(trackIndex(undefined)).toBe(-1);
 });
 it("renders negative bars to the left and guards nonnumeric labels",()=>{
  expect(signedBar(-5,10)).toEqual({x:215,width:105});expect(signedBar(5,10)).toEqual({x:320,width:105});
  expect(signedBar(0,0)).toEqual({x:320,width:0});expect(numericValue("empty")).toBeNull();expect(numericValue("-4")).toBe(-4);expect(lerp(2,8,.5)).toBe(5);
 });
});
