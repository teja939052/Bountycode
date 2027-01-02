import {afterEach,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import ConceptExperiment from "./ConceptExperiment";
afterEach(cleanup);

it("predicts parity, reveals prefix boundaries, and compares changed queries without a pre-reveal result",async()=>{
 render(<ConceptExperiment skill="dsa.prefix_sum" lessonId="kinetic.dsa.pattern.prefix.17.v5"/>);
 const prediction=await screen.findByLabelText(/Predict the parity of each queried sum/);
 expect(screen.queryByRole("img",{name:/Analytical work for full-range queries/})).toBeNull();
 expect(screen.queryByText(/Range parities:/)).toBeNull();
 fireEvent.change(prediction,{target:{value:"1"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Range parities: \[1\]/)).toBeTruthy();
 fireEvent.keyDown(screen.getByRole("group",{name:"Replay keyboard controls"}),{key:"End"});
 expect(screen.getByRole("img",{name:/Analytical work for full-range queries/})).toBeTruthy();
 expect(screen.getByText("Analytical model · not measured time")).toBeTruthy();
 fireEvent.change(screen.getByLabelText("Half-open query ranges"),{target:{value:"0:0,0:2,1:4"}});
 expect(screen.queryByText(/Range parities:/)).toBeNull();
 fireEvent.change(prediction,{target:{value:"0,1,1"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Range parities: \[0,1,1\]/)).toBeTruthy();
 expect(screen.getByRole("region",{name:"Compare experiments"})).toBeTruthy();
});
it("distinguishes global prefix weight from the changed local starting weight",async()=>{
 render(<ConceptExperiment skill="dsa.prefix_sum" lessonId="kinetic.dsa.pattern.prefix.22.v5"/>);
 const prediction=await screen.findByLabelText(/Predict each weighted range sum/);
 fireEvent.change(prediction,{target:{value:"26"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Weighted range sums: \[26\]/)).toBeTruthy();
 fireEvent.change(screen.getByLabelText("Local starting weight"),{target:{value:"0"}});
 fireEvent.change(prediction,{target:{value:"14"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Weighted range sums: \[14\]/)).toBeTruthy();
 fireEvent.keyDown(screen.getByRole("group",{name:"Replay keyboard controls"}),{key:"End"});
 expect(screen.getByRole("img",{name:/Value arithmetic operations/})).toBeTruthy();
});

it("explains a signed counterexample without accepting an invalid lower bound",async()=>{
 render(<ConceptExperiment skill="dsa.prefix_sum" lessonId="kinetic.dsa.pattern.prefix.20.v5"/>);
 const prediction=await screen.findByLabelText(/Predict the first reaching prefix length/);
 fireEvent.change(screen.getByLabelText("Signed values"),{target:{value:"4,-6,3"}});
 fireEvent.change(screen.getByLabelText("Target threshold"),{target:{value:"2"}});
 fireEvent.change(prediction,{target:{value:"1"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*First reaching length: 1/)).toBeTruthy();
 fireEvent.keyDown(screen.getByRole("group",{name:"Replay keyboard controls"}),{key:"End"});
 expect(screen.getByText(/Negative increments break monotonicity/)).toBeTruthy();
});
it("supports all equilibrium matches, not only the first",async()=>{
 render(<ConceptExperiment skill="dsa.prefix_sum" lessonId="kinetic.dsa.pattern.prefix.21.v5"/>);
 const prediction=await screen.findByLabelText(/Predict the first matching index/);
 fireEvent.change(screen.getByLabelText("Signed values"),{target:{value:"0,0,0"}});
 fireEvent.change(screen.getByLabelText("Tie policy"),{target:{value:"all"}});
 fireEvent.change(prediction,{target:{value:"0,1,2"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Balance result: \[0,1,2\]/)).toBeTruthy();
});

it("renders an actual overlap and separates mathematical static-query work from timing",async()=>{
 render(<ConceptExperiment skill="dsa.arrays" lessonId="kinetic.dsa.pattern.prefix.19.v5"/>);
 const prediction=await screen.findByLabelText(/Predict each range extremum/);
 fireEvent.change(prediction,{target:{value:"1"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Range extrema: \[1\]/)).toBeTruthy();
 fireEvent.keyDown(screen.getByRole("group",{name:"Replay keyboard controls"}),{key:"End"});
 expect(screen.getByRole("img",{name:/Analytical static range comparisons/})).toBeTruthy();
 fireEvent.change(screen.getByLabelText("Extremum"),{target:{value:"max"}});
 fireEvent.change(prediction,{target:{value:"5"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*Range extrema: \[5\]/)).toBeTruthy();
});
