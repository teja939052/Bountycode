import {it,expect} from "vitest";
import {fireEvent,render,screen} from "@testing-library/react";
import {binarySearch} from "./binarySearch";
import ApproachComparison from "./ApproachComparison";

it("counts examined array cells for hits, misses and early exits",()=>{
 for(const [target,counts] of [[3,[1,3]],[18,[4,1]],[31,[6,2]],[49,[8,4]]] as const){
  const {methods}=binarySearch.compare!({target});
  expect(methods.map(m=>m.frames.length)).toEqual(counts);
  expect(methods.every(m=>m.frames.every(f=>f.cells.filter(c=>c.active).length===1))).toBe(true);
 }
});
it("holds a finished method while the other continues",()=>{
 render(<ApproachComparison comparison={binarySearch.compare!({target:31})}/>);
 fireEvent.change(screen.getByRole("slider"),{target:{value:"5"}});
 expect(screen.getByText(/6 array positions inspected · Finished/)).toBeTruthy();
 expect(screen.getByText(/2 array positions inspected · Finished/)).toBeTruthy();
});
