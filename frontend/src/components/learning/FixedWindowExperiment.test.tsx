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
 fireEvent.click(within(trace).getByRole("button",{name:"Next"}));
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
