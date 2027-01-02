import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {afterEach,beforeAll,expect,it} from "vitest";
import ConceptExperiment from "./ConceptExperiment";

afterEach(cleanup);
beforeAll(async()=>{await import("./ComputedModelExperiment")});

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
