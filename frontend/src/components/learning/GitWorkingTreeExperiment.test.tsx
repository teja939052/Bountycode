import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {afterEach,beforeAll,expect,it} from "vitest";
import ConceptExperiment from "./ConceptExperiment";

afterEach(cleanup);
beforeAll(async()=>{await import("./ComputedModelExperiment")});

it("requires failed pull-request checks to be investigated",async()=>{
 render(<ConceptExperiment skill="software_engineering.code_review" lessonId="kinetic.git_se.009.v2"/>);
 const prediction=await screen.findByLabelText("Predict next review step");
 fireEvent.change(prediction,{target:{value:"investigate failures"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Next step: investigate failures");
 fireEvent.change(screen.getByLabelText("Automated checks"),{target:{value:"pass"}});
 fireEvent.change(prediction,{target:{value:"await review"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Next step: await review");
});

it("compares reset modes across HEAD, index and tracked working files",async()=>{
 render(<ConceptExperiment skill="software_engineering.git_version_control" lessonId="kinetic.git_se.011.v2"/>);
 const mode=await screen.findByLabelText("Reset mode");
 const prediction=screen.getByLabelText("Predict HEAD, index and working tree");
 for(const [choice,answer] of [["soft","old, staged, edited"],["mixed","old, old, edited"],["hard","old, old, old"]]){
  fireEvent.change(mode,{target:{value:choice}});
  fireEvent.change(prediction,{target:{value:answer}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent(`Final snapshots: ${answer}`);
 }
});

it("preserves published history when reverting and exposes a possible conflict",async()=>{
 render(<ConceptExperiment skill="software_engineering.git_version_control" lessonId="kinetic.git_se.010.v2"/>);
 const outcome=await screen.findByLabelText("Applying the inverse");
 const prediction=screen.getByLabelText("Predict new commit or conflict");
 fireEvent.change(prediction,{target:{value:"new commit"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Revert outcome: new commit");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("A → B → C → R")).toBeInTheDocument();
 fireEvent.change(outcome,{target:{value:"conflict"}});
 fireEvent.change(prediction,{target:{value:"conflict"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Revert outcome: conflict");
});

it("shows fetch updating the remote-tracking branch without merging local main",async()=>{
 render(<ConceptExperiment skill="software_engineering.git_version_control" lessonId="kinetic.git_se.008.v2"/>);
 fireEvent.change(await screen.findByLabelText("Predict origin/main after the action"),{target:{value:"B"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("origin/main: B");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText(/does not merge B into local main/)).toBeInTheDocument();
});

it("keeps an edited conflict unmerged until it is staged",async()=>{
 render(<ConceptExperiment skill="software_engineering.merge_rebase" lessonId="kinetic.git_se.007.v2"/>);
 const step=await screen.findByLabelText("Resolution step");
 const prediction=screen.getByLabelText("Predict conflict state");
 fireEvent.change(prediction,{target:{value:"unmerged"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Conflict state: unmerged");
 fireEvent.change(step,{target:{value:"stage"}});
 fireEvent.change(prediction,{target:{value:"staged"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Conflict state: staged");
 fireEvent.change(step,{target:{value:"complete"}});
 fireEvent.change(prediction,{target:{value:"merge complete"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Conflict state: merge complete");
});

it("shows rebase producing a replacement commit or pausing for conflict",async()=>{
 render(<ConceptExperiment skill="software_engineering.merge_rebase" lessonId="kinetic.git_se.006.v2"/>);
 const outcome=await screen.findByLabelText("Replay outcome");
 const prediction=screen.getByLabelText("Predict replacement commit or conflict");
 fireEvent.change(prediction,{target:{value:"replacement commit"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Rebase outcome: replacement commit");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("F-prime")).toBeInTheDocument();
 fireEvent.change(outcome,{target:{value:"conflict"}});
 fireEvent.change(prediction,{target:{value:"conflict"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Rebase outcome: conflict");
});

it("compares diverged merge ancestry with a fast-forward",async()=>{
 render(<ConceptExperiment skill="software_engineering.merge_rebase" lessonId="kinetic.git_se.005.v2"/>);
 const history=await screen.findByLabelText("Branch history");
 const prediction=screen.getByLabelText("Predict merge commit or fast-forward");
 fireEvent.change(prediction,{target:{value:"merge commit"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Merge outcome: merge commit");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("B, C")).toBeInTheDocument();
 fireEvent.change(history,{target:{value:"linear"}});
 fireEvent.change(prediction,{target:{value:"fast-forward"}});
 fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
 expect(screen.getByRole("status")).toHaveTextContent("Merge outcome: fast-forward");
});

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
