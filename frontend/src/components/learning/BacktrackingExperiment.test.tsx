import {afterEach,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen,within} from "@testing-library/react";
import ConceptExperiment from "./ConceptExperiment";
import {backtrackingExperiments} from "./backtrackingExperiments";

afterEach(cleanup);
const expected:Record<string,number>={
  "kinetic.dsa.pattern.backtracking.01.v3":8,
  "kinetic.dsa.pattern.backtracking.02.v3":8,
  "kinetic.dsa.pattern.backtracking.03.v3":8,
  "kinetic.dsa.pattern.backtracking.07.v3":2,
  "kinetic.dsa.pattern.backtracking.08.v3":2,
  "kinetic.dsa.pattern.backtracking.09.v3":2,
};
it.each(Object.entries(expected))("binds %s to its own editable model",async(lessonId,count)=>{
  render(<ConceptExperiment skill="dsa.backtracking" lessonId={lessonId}/>);
  const prediction=await screen.findByLabelText("Predict the number of solutions");
  expect(screen.queryByRole("region",{name:backtrackingExperiments[lessonId as keyof typeof backtrackingExperiments].title})).toBeNull();
  fireEvent.change(prediction,{target:{value:String(count)}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent(`Prediction matched. The model found ${count} solution(s).`);
});

it("draws queen conflicts, resets after an edit and handles impossible boards",async()=>{
  const lessonId="kinetic.dsa.pattern.backtracking.09.v3";
  render(<ConceptExperiment skill="dsa.backtracking" lessonId={lessonId}/>);
  const size=await screen.findByLabelText("Board size");
  const prediction=screen.getByLabelText("Predict the number of solutions");
  fireEvent.change(prediction,{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  const player=within(screen.getByRole("region",{name:"Place non-attacking queens"}));
  expect(player.getByRole("cell",{name:"Row 0, column 0: ·"})).toBeVisible();
  fireEvent.click(player.getByRole("button",{name:"Next"}));
  expect(player.getByRole("cell",{name:"Row 0, column 0: Q"})).toBeVisible();
  fireEvent.change(size,{target:{value:"3"}});
  expect(screen.queryByRole("region",{name:"Place non-attacking queens"})).toBeNull();
  expect(prediction).toHaveValue(null);
  fireEvent.change(prediction,{target:{value:"0"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("0 solution(s)");
  fireEvent.click(screen.getByRole("button",{name:"Restore example"}));
  expect(size).toHaveValue("4");
  expect(screen.queryByRole("region",{name:"Place non-attacking queens"})).toBeNull();
});

it("keeps a cell available for sibling word paths after undo",async()=>{
  render(<ConceptExperiment skill="dsa.backtracking" lessonId="kinetic.dsa.pattern.backtracking.08.v3"/>);
  await screen.findByLabelText("Word to find");
  fireEvent.change(screen.getByLabelText("Predict the number of solutions"),{target:{value:"2"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  const player=within(screen.getByRole("region",{name:"Search a grid without reusing a cell"}));
  fireEvent.click(player.getByRole("button",{name:"Next"}));
  expect(player.getByRole("cell",{name:"Row 0, column 0: A, path step 1"})).toBeVisible();
  fireEvent.keyDown(player.getByRole("group",{name:"Replay keyboard controls"}),{key:"End"});
  expect(player.queryByRole("cell",{name:/path step/})).toBeNull();
});

it("does not show these examples for an unrelated module sharing the same skill",()=>{
  const {container}=render(<ConceptExperiment skill="dsa.backtracking" lessonId="unbound-module"/>);
  expect(container.firstChild).toBeNull();
});
