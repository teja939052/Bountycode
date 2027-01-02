import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {afterEach,beforeAll,expect,it} from "vitest";
import ConceptExperiment from "./ConceptExperiment";

afterEach(cleanup);
beforeAll(async()=>{await import("./ComputedModelExperiment")});

it("creates a branch at the current commit and advances only the checked-out branch",async()=>{
 render(<ConceptExperiment skill="software_engineering.branching_strategies" lessonId="kinetic.git_se.004.v2"/>);
 const action=await screen.findByLabelText("Branch action");
 fireEvent.change(screen.getByLabelText("Predict feature branch commit"),{target:{value:"A"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Feature points to: A");
 fireEvent.change(action,{target:{value:"commit"}});
 fireEvent.change(screen.getByLabelText("Predict feature branch commit"),{target:{value:"B"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Feature points to: B");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText(/Main still points to A/)).toBeInTheDocument();
});

it("shows the second local commit points to the first without pushing",async()=>{
 render(<ConceptExperiment skill="software_engineering.git_version_control" lessonId="kinetic.git_se.003.v2"/>);
 fireEvent.change(await screen.findByLabelText("Predict the second commit's parent"),{target:{value:"A"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Parent commit: A");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText(/separate push is needed/)).toBeInTheDocument();
});

it("traces an edit, stage and local commit without claiming a push",async()=>{
 render(<ConceptExperiment skill="software_engineering.git_version_control" lessonId="kinetic.git_se.001.v2"/>);
 fireEvent.change(await screen.findByLabelText("Git operation"),{target:{value:"stage"}});
 fireEvent.change(screen.getByLabelText("Predict repository status"),{target:{value:"staged change, not committed"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
 expect(screen.getByRole("status")).toHaveTextContent("Observed state: staged change, not committed");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("HEAD")).toBeInTheDocument();
 expect(screen.getByText("Index")).toBeInTheDocument();
 expect(screen.getByText("Working tree")).toBeInTheDocument();
});
