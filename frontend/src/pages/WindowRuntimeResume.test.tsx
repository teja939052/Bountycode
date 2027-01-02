// @vitest-environment jsdom
import {afterEach,expect,it,vi} from "vitest";
import {cleanup,fireEvent,render,screen,waitFor} from "@testing-library/react";
import {MemoryRouter,Route,Routes} from "react-router-dom";
import CresnelLessonLab from "./CresnelLessonLab";
import api from "@/services/api";
import {requestWithRetry} from "@/services/api/request";

vi.mock("@/services/api",()=>({default:{lessonRuntime:{startSession:vi.fn(),submitInteraction:vi.fn()}}}));
vi.mock("@/services/api/request",()=>({requestWithRetry:vi.fn()}));
afterEach(()=>{cleanup();vi.resetAllMocks()});

it("restores the saved WINDOW teaching cursor after returning to the lab",async()=>{
 const slug="kinetic.dsa.pattern.sliding-window.02.v3";
 const lesson={id:slug,title:"Rolling sums",skill_id:"dsa.sliding_window",content_version:"3",
  steps:[{title:"Concept",content:"Trace the sum.",step_type:"explain"},{title:"Worked example",content:"Compare sums.",step_type:"explain"}]};
 const start={session_id:"session",student_id:"learner",lesson_id:slug,version:"3",current_step_index:0,revision:0,state:"presenting",completed:false};
 vi.mocked(requestWithRetry).mockResolvedValue(lesson);
 vi.mocked(api.lessonRuntime.startSession).mockResolvedValueOnce(start).mockResolvedValueOnce({...start,current_step_index:1,revision:1});
 vi.mocked(api.lessonRuntime.submitInteraction).mockResolvedValue({correct:null,score:0,max_score:0,feedback:"Saved",next_state:"transitioning",misconception_id:null,hint:null,current_step_index:1,revision:1,completed:false});
 const view=()=> <MemoryRouter initialEntries={["/lab/"+slug]}><Routes><Route path="/lab/:slug" element={<CresnelLessonLab/>}/></Routes></MemoryRouter>;
 const first=render(view());
 expect(await screen.findByRole("heading",{name:"Concept"})).toBeTruthy();
 expect(await screen.findByLabelText("Predict the maximum sum for the chosen window length")).toBeTruthy();
 fireEvent.click(screen.getByRole("button",{name:"Continue"}));
 await waitFor(()=>expect(screen.getByRole("heading",{name:"Worked example"})).toBeTruthy());
 expect(vi.mocked(api.lessonRuntime.submitInteraction)).toHaveBeenCalledWith("session","learner","continue",expect.objectContaining({expected_step_index:0,expected_revision:0}));
 first.unmount();
 render(view());
 expect(await screen.findByRole("heading",{name:"Worked example"})).toBeTruthy();
 expect(screen.getByText("1 / 2 teaching steps")).toBeTruthy();
});


it("offers the original lesson check after saved WINDOW teaching steps finish",async()=>{
 const slug="kinetic.dsa.pattern.sliding-window.02.v3";
 vi.mocked(requestWithRetry).mockResolvedValue({id:slug,title:"Rolling sums",skill_id:"dsa.sliding_window",content_version:"3",steps:[{title:"Concept",step_type:"explain"}]});
 vi.mocked(api.lessonRuntime.startSession).mockResolvedValue({session_id:"session",student_id:"learner",lesson_id:slug,version:"3",current_step_index:1,revision:1,state:"completed",completed:true});
 render(<MemoryRouter initialEntries={["/lab/"+slug]}><Routes><Route path="/lab/:slug" element={<CresnelLessonLab/>}/><Route path="/lessons/:lessonId" element={<p>Lesson check destination</p>}/></Routes></MemoryRouter>);
 fireEvent.click(await screen.findByRole("button",{name:"Review lesson and take its check"}));
 expect(await screen.findByText("Lesson check destination")).toBeTruthy();
});
