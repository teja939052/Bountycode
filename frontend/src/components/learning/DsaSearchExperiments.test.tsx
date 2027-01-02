import {afterEach,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import ConceptExperiment from "./ConceptExperiment";
afterEach(cleanup);
it("requires a prediction before revealing source-bound search comparison and the analytical curves",async()=>{
 render(<ConceptExperiment skill="dsa.binary_search" lessonId="kinetic.dsa.pattern.binary-search.03.v3"/>);
 const prediction=await screen.findByLabelText("Predict the first matching index (−1 if absent)");
 expect(screen.queryByRole("img",{name:/Successful forward search/})).toBeNull();
 fireEvent.change(prediction,{target:{value:"1"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByText(/Prediction matched.*First matching index: 1/)).toBeTruthy();
 fireEvent.keyDown(screen.getByRole("group",{name:"Replay keyboard controls"}),{key:"End"});
 expect(screen.getByRole("img",{name:/Successful forward search: cases/})).toBeTruthy();
 expect(screen.getByText("Analytical model · not measured time")).toBeTruthy();
});
it("opens recursive search and renders modeled active-frame growth",async()=>{
 render(<ConceptExperiment skill="dsa.recursion" lessonId="kinetic.dsa.pattern.recursion.06.v3"/>);
 fireEvent.change(await screen.findByLabelText("Predict the first matching index (−1 if absent)"),{target:{value:"1"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 fireEvent.keyDown(screen.getByRole("group",{name:"Replay keyboard controls"}),{key:"End"});
 expect(screen.getByRole("img",{name:/Worst-case active call depth/})).toBeTruthy();
 expect(screen.getByText(/n \+ 1 \(missing target\)/)).toBeTruthy();
});
