// @vitest-environment jsdom
import React,{useState} from "react";
import {afterEach,expect,it,vi} from "vitest";
import {act,cleanup,fireEvent,render,screen,waitFor} from "@testing-library/react";
vi.mock("./GuideCreature",()=>({default:()=>null}));
vi.mock("../../services/api/lessons",()=>({lessonsApi:{learningContext:vi.fn()}}));
vi.mock("../../services/api/request",()=>({requestWithRetry:vi.fn()}));
import CresnelDoubts from "./CresnelDoubts";
import {contextFacts} from "../../utils/cresnelContext.mjs";
import {lessonsApi} from "../../services/api/lessons";
import {requestWithRetry} from "../../services/api/request";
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


it("aborts an old step explanation and ignores late responses without locking the new step",async()=>{
 vi.mocked(lessonsApi.learningContext).mockResolvedValue({skill_id:"java.variables",status:"available",assessment_available:1,mastery:null,open_repair_count:0});
 let resolveOld!:(value:unknown)=>void;
 const old=new Promise(resolve=>{resolveOld=resolve});
 vi.mocked(requestWithRetry).mockReset().mockReturnValueOnce(old as never).mockResolvedValueOnce({message:"New step explanation",status:"ok",remaining_requests:1});
 const facts=contextFacts({content:"Visible teaching."});
 const {rerender}=render(<CresnelDoubts lessonSlug="fixture" teachingStepId="one" title="One" facts={facts}/>);
 fireEvent.click(screen.getByRole("button",{name:/Ask Cresnel/}));
 const input=await screen.findByLabelText("Ask for a different explanation");
 fireEvent.change(input,{target:{value:"Why this?"}});
 fireEvent.click(screen.getByRole("button",{name:"Ask Cresnel"}));
 expect(await screen.findByRole("button",{name:"Asking…"})).toBeDisabled();
 const firstRequest=vi.mocked(requestWithRetry).mock.calls[0][1];
 rerender(<CresnelDoubts lessonSlug="fixture" teachingStepId="two" title="Two" facts={facts}/>);
 await waitFor(()=>expect(firstRequest?.signal?.aborted).toBe(true));
 const newInput=await screen.findByLabelText("Ask for a different explanation");
 expect(newInput).toHaveValue("");
 fireEvent.change(newInput,{target:{value:"Explain two"}});
 fireEvent.click(screen.getByRole("button",{name:"Ask Cresnel"}));
 expect(await screen.findByText("New step explanation")).toBeTruthy();
 await act(async()=>resolveOld({message:"Stale step explanation",status:"ok",remaining_requests:0}));
 expect(screen.queryByText("Stale step explanation")).toBeNull();
 expect(screen.getByText("New step explanation")).toBeTruthy();
 expect(screen.getByText(/1 AI requests remaining/)).toBeTruthy();
});

it("keeps an exhausted allowance within a module but resets it on another module, and disables AI in review",async()=>{
 vi.mocked(lessonsApi.learningContext).mockResolvedValue({skill_id:"java.variables",status:"available",assessment_available:1,mastery:null,open_repair_count:0});
 vi.mocked(requestWithRetry).mockReset().mockResolvedValueOnce({message:"Last explanation",status:"ok",remaining_requests:0});
 const facts=contextFacts({content:"Visible teaching."});
 const {rerender}=render(<CresnelDoubts lessonSlug="first" teachingStepId="one" visibleStepId="one" title="One" facts={facts}/>);
 fireEvent.click(screen.getByRole("button",{name:/Ask Cresnel/}));
 fireEvent.change(await screen.findByLabelText("Ask for a different explanation"),{target:{value:"Explain"}});
 fireEvent.click(screen.getByRole("button",{name:"Ask Cresnel"}));
 expect(await screen.findByText("Last explanation")).toBeTruthy();
 rerender(<CresnelDoubts lessonSlug="first" teachingStepId="two" visibleStepId="two" title="Two" facts={facts}/>);
 expect(screen.queryByLabelText("Ask for a different explanation")).toBeNull();
 fireEvent.click(screen.getByRole("button",{name:/Ask Cresnel/}));
 expect(await screen.findByText(/0 AI requests remaining/)).toBeTruthy();
 expect(screen.getByRole("button",{name:"Ask Cresnel"})).toBeDisabled();
 expect(screen.queryByText("Last explanation")).toBeNull();
 rerender(<CresnelDoubts lessonSlug="second" teachingStepId="one" visibleStepId="one" title="Next" facts={facts}/>);
 fireEvent.click(screen.getByRole("button",{name:/Ask Cresnel/}));
 expect(await screen.findByText(/Up to 3 AI requests per module/)).toBeTruthy();
 fireEvent.change(screen.getByLabelText("Ask for a different explanation"),{target:{value:"Next question"}});
 expect(screen.getByRole("button",{name:"Ask Cresnel"})).not.toBeDisabled();
 rerender(<CresnelDoubts lessonSlug="second" teachingStepId="one" visibleStepId="one" title="Review" facts={facts} reviewOnly/>);
 expect(screen.queryByLabelText("Ask for a different explanation")).toBeNull();
});
