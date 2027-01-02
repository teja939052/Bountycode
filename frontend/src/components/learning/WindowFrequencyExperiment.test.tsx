import {afterEach,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import ConceptExperiment from "./ConceptExperiment";
afterEach(cleanup);
it("opens the exact frequency lesson and checks the predicted sequence",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.04.v3"/>);
 const prediction=await screen.findByLabelText("Predict distinct counts for each complete window (comma-separated)");
 fireEvent.change(prediction,{target:{value:"2,3"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Distinct counts: \[2,3\]/)).toBeTruthy();
});
it("opens the signed counterexample and compares both answers",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.12.v3"/>);
 const prediction=await screen.findByLabelText("Predict the two best lengths: nonnegative-only rule, exhaustive search");
 fireEvent.change(prediction,{target:{value:"1,2"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Rule and exhaustive lengths: \[1,2\]/)).toBeTruthy();
});

it("opens the v5 fixed-frequency transfer with its own source example",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.14.v5"/>);
 const prediction=await screen.findByLabelText("Predict distinct counts for each complete window (comma-separated)");
 expect(screen.getByLabelText("Values in order")).toHaveValue("1,2,1,3,2");
 fireEvent.change(prediction,{target:{value:"2,3,3"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Distinct counts: \[2,3,3\]/)).toBeTruthy();
});


it("explains the signed-input assumption and accepts all bounded list input",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.12.v3"/>);
 expect(await screen.findByRole("complementary",{name:"Window strategy"})).toHaveTextContent("negative values");
 expect(screen.getByLabelText("Signed values")).toHaveAttribute("maxLength","256");
});


it.each([
 ["kinetic.dsa.pattern.sliding-window.05.v3","Predict the number of subarrays with at most k distinct values","8","Valid subarrays: 8"],
 ["kinetic.dsa.pattern.sliding-window.06.v3","Predict the number of subarrays with exactly k distinct values","7","Exact-count subarrays: 7"],
])("opens the distinct-window source %s and checks a prediction",async(id,label,value,result)=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId={id}/>);
 const prediction=await screen.findByLabelText(label);
 fireEvent.change(prediction,{target:{value}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText((text)=>text.includes("Prediction matched.")&&text.includes(result))).toBeTruthy();
});


it("opens the fixed-window deque source and predicts its maxima",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.03.v3"/>);
 const prediction=await screen.findByLabelText("Predict the maximum of each complete window (comma-separated)");
 fireEvent.change(prediction,{target:{value:"2,4,4"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText((text)=>text.includes("Prediction matched.")&&text.includes("Window maxima: [2,4,4]"))).toBeTruthy();
});


it("opens the shortest positive-window lesson and requires its prediction",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.08.v3"/>);
 const prediction=await screen.findByLabelText("Predict the shortest valid window length");
 fireEvent.change(prediction,{target:{value:"2"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Shortest valid window length: 2/)).toBeTruthy();
});


it("opens the exact average-threshold source and checks a prediction",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.13.v5"/>);
 const prediction=await screen.findByLabelText("Predict how many window averages meet the threshold");
 fireEvent.change(prediction,{target:{value:"2"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Qualifying windows: 2/)).toBeTruthy();
});


it.each([
 ["kinetic.dsa.pattern.sliding-window.09.v3","Predict the longest no-repeat range length","3","Longest no-repeat length: 3"],
 ["kinetic.dsa.pattern.sliding-window.10.v3","Predict the longest range within the replacement budget","3","Longest valid range length: 3"],
])("opens the source-bound WINDOW lesson %s",async(id,label,value,result)=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId={id}/>);
 const prediction=await screen.findByLabelText(label);
 fireEvent.change(prediction,{target:{value}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(text=>text.includes("Prediction matched.")&&text.includes(result))).toBeTruthy();
});


it("opens the fixed-window boundary source and predicts the number of ranges",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.01.v3"/>);
 const prediction=await screen.findByLabelText("Predict the number of valid nonempty windows");
 fireEvent.change(prediction,{target:{value:"3"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Valid windows: 3/)).toBeTruthy();
});

it("opens monotonic feasibility and reuses the signed model after changing the assumption",async()=>{
 render(<ConceptExperiment skill="dsa.sliding_window" lessonId="kinetic.dsa.pattern.sliding-window.11.v3"/>);
 const prediction=await screen.findByLabelText("Predict both longest lengths: shrinking rule, exhaustive search");
 fireEvent.change(prediction,{target:{value:"2,2"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Rule and exhaustive lengths: \[2,2\]/)).toBeTruthy();
 fireEvent.change(screen.getByLabelText("Values in order"),{target:{value:"5,-4"}});
 fireEvent.change(screen.getByLabelText("Maximum allowed sum"),{target:{value:"2"}});
 fireEvent.change(prediction,{target:{value:"1,2"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Rule and exhaustive lengths: \[1,2\]/)).toBeTruthy();
 expect(screen.getByRole("region",{name:"Compare experiments"})).toBeTruthy();
});

it.each([
 ["kinetic.dsa.pattern.sliding-window.15.v5","dsa.fixed_sliding_window","Predict the minimum window start and sum (comma-separated)","1,3","Start and sum: [1,3]"],
 ["kinetic.dsa.pattern.sliding-window.16.v5","dsa.variable_sliding_window","Predict at-most and exactly-k counts (comma-separated)","5,4","At-most and exact counts: [5,4]"],
 ["kinetic.dsa.pattern.sliding-window.17.v5","dsa.variable_sliding_window","Predict the number of subarrays containing all required symbols","3","Valid subarrays: 3"],
 ["kinetic.dsa.pattern.sliding-window.18.v5","dsa.variable_sliding_window","Predict the longest feasible length","4","Longest length: 4"],
])("binds v5 source %s through prediction and replay",async(id,skill,label,value,result)=>{
 render(<ConceptExperiment skill={skill} lessonId={id}/>);
 const prediction=await screen.findByLabelText(label);
 fireEvent.change(prediction,{target:{value}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(text=>text.includes("Prediction matched.")&&text.includes(result))).toBeTruthy();
});
