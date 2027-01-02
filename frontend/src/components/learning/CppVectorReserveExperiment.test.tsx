import {afterEach,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import ConceptExperiment from "./ConceptExperiment";
afterEach(cleanup);
it("asks for prediction before revealing iterator invalidation",async()=>{
 render(<ConceptExperiment lessonId="kinetic.cpp.047.v1" skill="cpp.stl_containers"/>);
 const answer=await screen.findByLabelText("Predict valid or invalidated");
 expect(screen.queryByLabelText("Authored source with current line highlighted")).toBeNull();
 fireEvent.change(answer,{target:{value:"invalidated"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Iterator after reserve: invalidated");
 fireEvent.change(screen.getByLabelText("Requested capacity"),{target:{value:"equal"}});
 fireEvent.change(answer,{target:{value:"valid"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Iterator after reserve: valid");
});
