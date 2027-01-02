import {afterEach,expect,it,vi} from "vitest";
import {act,cleanup,fireEvent,render,screen,within} from "@testing-library/react";
import ConceptExperiment from "./ConceptExperiment";
import FixedWindowExperiment from "./FixedWindowExperiment";

afterEach(()=>{cleanup();vi.useRealTimers()});

it("connects the fixed-window skill to an editable, unscored trace",async()=>{
 render(<ConceptExperiment skill="dsa.fixed_sliding_window"/>);
 const values=await screen.findByLabelText("Array values");
 fireEvent.change(values,{target:{value:"-8,-1,-3"}});
 fireEvent.change(screen.getByLabelText("Window size k"),{target:{value:"2"}});
 expect(screen.getByText(/Inputs changed/)).toBeTruthy();
 expect(screen.queryByRole("region",{name:"Fixed-window trace"})).toBeNull();
 fireEvent.click(screen.getByRole("button",{name:"Build trace"}));
 const trace=screen.getByRole("region",{name:"Fixed-window trace"});
 expect(within(trace).getByText(/First complete window: sum -9; best -9/)).toBeTruthy();
 fireEvent.click(within(trace).getByRole("button",{name:"Next"}));
 expect(within(trace).getByText(/incomplete; best remains -9/)).toBeTruthy();
 expect(within(trace).getByLabelText("Index 0: -8, outside current window")).toBeTruthy();
 expect(within(trace).getByLabelText("Index 1: -1, in current window")).toBeTruthy();
 fireEvent.click(within(trace).getByRole("button",{name:"Next"}));
 expect(within(trace).getByText(/Add -3:/)).toBeTruthy();
 expect(within(trace).getByText("Maximum complete-window sum: -4")).toBeTruthy();
 expect(within(trace).getByText(/maximum average is exactly -4\/2/)).toBeTruthy();
 expect(screen.getByText(/not a compiler run or independent assessment/)).toBeTruthy();
});

it("clears the old trace and explains invalid sizes",async()=>{
 render(<ConceptExperiment skill="dsa.fixed_sliding_window"/>);
 const size=await screen.findByLabelText("Window size k");
 fireEvent.change(size,{target:{value:"0"}});
 fireEvent.click(screen.getByRole("button",{name:"Build trace"}));
 expect(screen.getByRole("alert")).toHaveTextContent("Use whole numbers from 1 to 5");
 expect(screen.queryByRole("region",{name:"Fixed-window trace"})).toBeNull();
});

it("does not attach the fixed-size example to a generic sliding-window skill",()=>{
 const {container}=render(<ConceptExperiment skill="dsa.sliding_window"/>);
 expect(container.firstChild).toBeNull();
});

it("cancels playback and clears the old result when inputs change",()=>{
 vi.useFakeTimers();
 render(<FixedWindowExperiment/>);
 fireEvent.click(screen.getByRole("button",{name:"Play"}));
 fireEvent.change(screen.getByLabelText("Array values"),{target:{value:"5,6"}});
 act(()=>vi.advanceTimersByTime(5000));
 expect(screen.queryByRole("region",{name:"Fixed-window trace"})).toBeNull();
 expect(screen.getByText(/Inputs changed/)).toBeTruthy();
 expect(screen.queryByText(/Maximum complete-window sum/)).toBeNull();
});


it("opens the source-bound rolling-sum lesson and requires a prediction before replay",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.02.v3"/>);
 const values=await screen.findByLabelText("Values in order");
 expect(values).toHaveValue("2,5,1,7,3");
 expect(screen.getByLabelText("Window length")).toHaveValue("3");
 const button=screen.getByRole("button",{name:"Build and compare trace"});
 expect(button).toBeDisabled();
 fireEvent.change(screen.getByLabelText("Predict the selected result: sum, or earliest start and sum"),{target:{value:"13"}});
 fireEvent.click(button);
 expect(screen.getByText(/Prediction matched.*Rolling window result: 13/)).toBeTruthy();
 fireEvent.change(values,{target:{value:"-5,-2,-8"}});
 fireEvent.change(screen.getByLabelText("Window length"),{target:{value:"2"}});
 fireEvent.change(screen.getByLabelText("Predict the selected result: sum, or earliest start and sum"),{target:{value:"-7"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Rolling window result: -7/)).toBeTruthy();
 expect(screen.getByRole("region",{name:"Compare experiments"})).toBeTruthy();
 fireEvent.change(screen.getByLabelText("Output contract"),{target:{value:"start-and-sum"}});
 expect(screen.queryByText(/Rolling window result:/)).toBeNull();
 fireEvent.change(screen.getByLabelText("Predict the selected result: sum, or earliest start and sum"),{target:{value:"-7"}});
 fireEvent.click(button);
 expect(screen.getByRole("alert")).toHaveTextContent("Predict two whole numbers: index, sum");
 expect(screen.queryByText(/Rolling window result:/)).toBeNull();
 fireEvent.change(screen.getByLabelText("Predict the selected result: sum, or earliest start and sum"),{target:{value:"0,-7"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Rolling window result: \[0,-7\]/)).toBeTruthy();
 fireEvent.keyDown(screen.getByRole("group",{name:"Replay keyboard controls"}),{key:"End"});
 expect(screen.getByText(/Both methods compare 1 complete candidates/)).toBeTruthy();

});


it("opens the nonnegative longest-window lesson and rejects negative inputs",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.07.v3"/>);
 const values=await screen.findByLabelText("Nonnegative values");
 expect(values).toHaveValue("2,1,3,1,1");
 const prediction=screen.getByLabelText("Predict the longest valid window length");
 fireEvent.change(prediction,{target:{value:"3"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Longest valid window length: 3/)).toBeTruthy();
 fireEvent.change(values,{target:{value:"5,-4"}});
 fireEvent.change(prediction,{target:{value:"2"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("alert")).toHaveTextContent("Use whole numbers from 0 to 10000");
});
