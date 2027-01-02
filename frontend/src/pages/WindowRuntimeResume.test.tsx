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
 const prediction=await screen.findByLabelText("Predict the selected result: sum, or earliest start and sum");
 const next=screen.getByRole("button",{name:"Continue"});
 expect(next).toBeDisabled();
 fireEvent.click(next);
 expect(api.lessonRuntime.submitInteraction).not.toHaveBeenCalled();
 fireEvent.change(prediction,{target:{value:"not a number"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("alert")).toHaveTextContent("Predict one whole-number sum");
 expect(next).toBeDisabled();
 fireEvent.change(prediction,{target:{value:"12"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/You predicted 12.*Rolling window result: 13/)).toBeTruthy();
 await waitFor(()=>expect(next).toBeEnabled());
 fireEvent.change(screen.getByLabelText("Values in order"),{target:{value:"3,1,2,4"}});
 expect(next).toBeDisabled();
 fireEvent.change(screen.getByLabelText("Window length"),{target:{value:"2"}});
 fireEvent.change(prediction,{target:{value:"6"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 await waitFor(()=>expect(next).toBeEnabled());
 fireEvent.click(next);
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

it("restores only the same authenticated tab's edited WINDOW experiment, comparison and paused replay",async()=>{
 sessionStorage.clear();
 const slug="kinetic.dsa.pattern.sliding-window.02.v3";
 const lesson={id:slug,title:"Rolling sums",skill_id:"dsa.sliding_window",content_version:"3",steps:[{title:"Concept",step_type:"explain"},{title:"Build",step_type:"explain"}]};
 const start={session_id:"session-A",student_id:"learner-A",lesson_id:slug,version:"3",current_step_index:0,revision:0,state:"presenting",completed:false};
 vi.mocked(requestWithRetry).mockResolvedValue(lesson);
 vi.mocked(api.lessonRuntime.startSession).mockResolvedValue(start);
 const renderLab=()=>render(<MemoryRouter initialEntries={["/lab/"+slug]}><Routes><Route path="/lab/:slug" element={<CresnelLessonLab/>}/></Routes></MemoryRouter>);
 let mounted=renderLab();
 const predictionLabel="Predict the selected result: sum, or earliest start and sum";
 const predict=async(value:string)=>{
  fireEvent.change(await screen.findByLabelText(predictionLabel),{target:{value}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 };
 await predict("13");
 fireEvent.change(screen.getByLabelText("Values in order"),{target:{value:"3,1,2,4"}});
 fireEvent.change(screen.getByLabelText("Window length"),{target:{value:"2"}});
 await predict("6");
 expect(screen.getByText(/Prediction matched.*Rolling window result: 6/)).toBeTruthy();
 expect(screen.getByRole("region",{name:"Compare experiments"})).toBeTruthy();
 fireEvent.change(screen.getByLabelText("Jump to illustration step"),{target:{value:"2"}});
 fireEvent.change(screen.getByLabelText("Speed"),{target:{value:"2"}});
 await waitFor(()=>expect((screen.getByLabelText("Jump to illustration step") as HTMLInputElement).value).toBe("2"));
 mounted.unmount();
 mounted=renderLab();
 expect(await screen.findByText(/Exploration draft restored in this browser tab/)).toBeTruthy();
 expect((screen.getByLabelText("Values in order") as HTMLInputElement).value).toBe("3,1,2,4");
 expect((screen.getByLabelText("Window length") as HTMLInputElement).value).toBe("2");
 expect((screen.getByLabelText(predictionLabel) as HTMLInputElement).value).toBe("6");
 expect(screen.getByRole("region",{name:"Compare experiments"})).toBeTruthy();
 expect((screen.getByLabelText("Jump to illustration step") as HTMLInputElement).value).toBe("2");
 expect((screen.getByLabelText("Speed") as HTMLSelectElement).value).toBe("2");
 expect(screen.getByRole("button",{name:"Play"})).toBeTruthy();
 expect(screen.getByRole("button",{name:"Continue"})).toBeEnabled();
 fireEvent.change(screen.getByLabelText("Values in order"),{target:{value:"9,1,2"}});
 fireEvent.change(screen.getByLabelText(predictionLabel),{target:{value:"10"}});
 mounted.unmount();
 mounted=renderLab();
 expect(await screen.findByText(/Exploration draft restored in this browser tab/)).toBeTruthy();
 expect((screen.getByLabelText(predictionLabel) as HTMLInputElement).value).toBe("10");
 expect(screen.queryByLabelText("Jump to illustration step")).toBeNull();
 expect(screen.queryByText(/Rolling window result:/)).toBeNull();
 expect(screen.getByRole("button",{name:"Continue"})).toBeDisabled();
 expect(api.lessonRuntime.submitInteraction).not.toHaveBeenCalled();
 mounted.unmount();
 vi.mocked(api.lessonRuntime.startSession).mockResolvedValue({...start,session_id:"session-B",student_id:"learner-B"});
 mounted=renderLab();
 expect((await screen.findByLabelText("Values in order") as HTMLInputElement).value).toBe("2,5,1,7,3");
 expect((screen.getByLabelText(predictionLabel) as HTMLInputElement).value).toBe("");
 expect(screen.queryByLabelText("Jump to illustration step")).toBeNull();
 mounted.unmount();sessionStorage.clear();
});
