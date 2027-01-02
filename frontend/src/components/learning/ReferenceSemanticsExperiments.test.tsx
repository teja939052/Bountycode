import {afterEach,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import ConceptExperiment from "./ConceptExperiment";
afterEach(cleanup);
it.each([
 ["kinetic.python.018.v1","python.list_comprehensions","Predict the resulting list, such as [1,4]","[0, 4, 16]","Resulting list: [0,4,16]"],
 ["kinetic.python.021.v1","python.mutable_immutable","Predict the last printed list, such as [1,2]","1,2","Last printed list: [1,2]"],
 ["kinetic.java.011.v1","java.classes_objects_java","Predict x[0] after the method returns","9","Caller array element: 9"],
])("shows the exact source-specific predictions and code replay for %s",async(id,skill,label,prediction,expected)=>{
 render(<ConceptExperiment lessonId={id} skill={skill}/>);
 const input=await screen.findByLabelText(label);
 expect(screen.queryByLabelText("Authored source with current line highlighted")).toBeNull();
 fireEvent.change(input,{target:{value:prediction}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
 expect(screen.getByRole("status")).toHaveTextContent(expected);
 expect(screen.getByLabelText("Authored source with current line highlighted")).toBeInTheDocument();
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("Step 2 of", {exact:false})).toBeInTheDocument();
});
it("changing the default strategy produces a genuinely different result",async()=>{
 render(<ConceptExperiment lessonId="kinetic.python.021.v1" skill="python.mutable_immutable"/>);
 const prediction=await screen.findByLabelText("Predict the last printed list, such as [1,2]");
 fireEvent.change(prediction,{target:{value:"[1,2]"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 fireEvent.change(screen.getByLabelText("Default argument strategy"),{target:{value:"fresh"}});
 expect(screen.queryByRole("status")).toBeNull();
 fireEvent.change(prediction,{target:{value:"[2]"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Last printed list: [2]");
 expect(screen.getByRole("region",{name:"Compare experiments"})).toHaveTextContent("[1,2] → [2]");
 expect(screen.getByLabelText("First changed recorded state")).toHaveTextContent("Step 1");
 expect(screen.getByLabelText("First changed recorded state")).toHaveTextContent("list A");
 expect(screen.getByLabelText("First changed recorded state")).toHaveTextContent("None");
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.queryByRole("region",{name:"Compare experiments"})).toBeNull();
});

it("aliasing and copying keep distinct list identities and computed outputs",async()=>{
 render(<ConceptExperiment lessonId="kinetic.python.001.v1" skill="python.object_references"/>);
 const prediction=await screen.findByLabelText("Predict the list printed by a, such as [1,2]");
 fireEvent.change(prediction,{target:{value:"[1,2]"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Printed list: [1,2]");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByRole("img",{name:"Connections. a to A, b to A"})).toBeInTheDocument();
 fireEvent.change(screen.getByLabelText("Binding strategy"),{target:{value:"copy"}});
 expect(screen.queryByRole("status")).toBeNull();
 fireEvent.change(prediction,{target:{value:"[1]"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Printed list: [1]");
 expect(screen.getByLabelText("First changed recorded state")).toHaveTextContent("Step 2");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByRole("img",{name:"Connections. a to A, b to B"})).toBeInTheDocument();
});

it("same Java hash does not imply equal lookup keys",async()=>{
 render(<ConceptExperiment lessonId="kinetic.java.023.v1" skill="java.collections_framework"/>);
 const prediction=await screen.findByLabelText("Predict the lookup value, or NULL");
 fireEvent.change(prediction,{target:{value:"7"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Lookup result: 7");
 fireEvent.change(screen.getByLabelText("Stored String key"),{target:{value:"Aa"}});
 fireEvent.change(screen.getByLabelText("Lookup String key"),{target:{value:"BB"}});
 fireEvent.change(prediction,{target:{value:"NULL"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Lookup result: NULL");
});

it("compares a JDK with a runtime when no class file exists",async()=>{
 render(<ConceptExperiment lessonId="kinetic.java.001.v1" skill="java.jvm_architecture"/>);
 const prediction=await screen.findByLabelText("Predict launched or not launched");
 fireEvent.change(prediction,{target:{value:"launched"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Sequence result: launched");
 fireEvent.change(screen.getByLabelText("Available tools"),{target:{value:"runtime"}});
 fireEvent.change(prediction,{target:{value:"not launched"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Sequence result: not launched");
});

it("separates report calculation from formatting",async()=>{
 render(<ConceptExperiment lessonId="kinetic.ct.004.v1" skill="computational_thinking.problem_decomposition"/>);
 const prediction=await screen.findByLabelText("Predict the total before formatting");
 fireEvent.change(prediction,{target:{value:"12"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Calculated total: 12");
 fireEvent.change(screen.getByLabelText("Report format"),{target:{value:"plain"}});
 fireEvent.change(prediction,{target:{value:"12"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Calculated total: 12");
 expect(screen.getByRole("region",{name:"Compare experiments"})).toHaveTextContent("12 → 12");
});

it("shows the invariant sum before the selected iteration",async()=>{
 render(<ConceptExperiment lessonId="kinetic.ct.029.v1" skill="computational_thinking.algorithmic_thinking"/>);
 const answer=await screen.findByLabelText("Predict total before the chosen position");
 fireEvent.change(answer,{target:{value:"8"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Total before position: 8");
 fireEvent.change(screen.getByLabelText("Next position"),{target:{value:"1"}});
 fireEvent.change(answer,{target:{value:"0"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Total before position: 0");
});

it("contrasts a C string's first NUL with the full array size",async()=>{
 render(<ConceptExperiment lessonId="kinetic.c.025.v1" skill="c.strings_c"/>);
 const answer=await screen.findByLabelText("Predict strlen and sizeof, such as [2,5]");
 fireEvent.change(answer,{target:{value:"[2,5]"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. strlen, sizeof: [2,5]");
 fireEvent.change(screen.getByLabelText("Letters before the first NUL"),{target:{value:""}});
 fireEvent.change(answer,{target:{value:"[0,3]"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. strlen, sizeof: [0,3]");
});

it("shows why an out-of-order TCP arrival keeps the cumulative ACK at the gap",async()=>{
 render(<ConceptExperiment lessonId="kinetic.cn.016.v1" skill="networking.tcp_ip_stack"/>);
 const answer=await screen.findByLabelText("Predict the ACK after the first arrival");
 fireEvent.change(answer,{target:{value:"200"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. First cumulative ACK: 200");
 fireEvent.change(screen.getByLabelText("Arrival order"),{target:{value:"gap_first"}});
 fireEvent.change(answer,{target:{value:"100"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. First cumulative ACK: 100");
});

it("compares a direction journey with its displacement",async()=>{
 render(<ConceptExperiment lessonId="kinetic.reasoning.006.v1" skill="reasoning.direction_sense"/>);
 const answer=await screen.findByLabelText("Predict the final coordinates, such as [0,4]");
 fireEvent.change(answer,{target:{value:"[0,4]"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Final position (east, north): [0,4]");
 fireEvent.change(screen.getByLabelText("West distance (km)"),{target:{value:"5"}});
 fireEvent.change(answer,{target:{value:"[-2,4]"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Final position (east, north): [-2,4]");
});
