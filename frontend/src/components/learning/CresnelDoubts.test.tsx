// @vitest-environment jsdom
import React,{useState} from "react";
import {afterEach,expect,it,vi} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
vi.mock("./GuideCreature",()=>({default:()=>null}));
import CresnelDoubts from "./CresnelDoubts";
import {contextFacts} from "../../utils/cresnelContext.mjs";
afterEach(cleanup);
it("reveals exactly one authorized authored hint at a time inside Cresnel",()=>{
 const hints=["Inspect the boundary.","Write the invariant."];
 function Fixture(){
  const [n,setN]=useState(0);
  return <CresnelDoubts lessonSlug="fixture" title="Boundary" reviewOnly facts={contextFacts({content:"Read the task."},undefined,hints.slice(0,n))} hintProgress={{revealed:n,total:hints.length,onReveal:()=>setN(x=>Math.min(x+1,hints.length))}}/>;
 }
 render(<Fixture/>);
 fireEvent.click(screen.getByRole("button",{name:/Ask Cresnel/}));
 expect(screen.queryByText(hints[0])).toBeNull();
 fireEvent.click(screen.getByRole("button",{name:"Reveal next hint (1/2)"}));
 expect(screen.getByText(hints[0])).toBeTruthy();
 expect(screen.queryByText(hints[1])).toBeNull();
 fireEvent.click(screen.getByRole("button",{name:"Reveal next hint (2/2)"}));
 expect(screen.getByText(hints[1])).toBeTruthy();
 expect(screen.queryByRole("button",{name:/Reveal next hint/})).toBeNull();
});
