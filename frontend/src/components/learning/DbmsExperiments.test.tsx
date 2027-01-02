import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {afterEach,beforeAll,expect,it} from "vitest";
import ConceptExperiment from "./ConceptExperiment";
afterEach(cleanup);
beforeAll(async()=>{await import("./ComputedModelExperiment")});
it.each([
  ["kinetic.dbms.002.v1","Predict candidate, superkey or neither","superkey","Key classification: superkey"],
  ["kinetic.dbms.004.v1","Predict conflicting student IDs count","1","Dependency conflicts: 1"],
  ["kinetic.dbms.014.v1","Predict what T2 reads","100","T2 observed balance: 100"],
  ["kinetic.dbms.extension.014.v3","Predict final schema column count","2","Schema columns: 2"],
  ["kinetic.dbms.extension.015.v3","Predict final tuple count","3","Current tuples: 3"],
  ["kinetic.expansion01.sql.005.v1","Predict the number of stored rows after both requests","1","Stored rows: 1"],
])("binds %s to its own relational interaction",async(lessonId,label,prediction,result)=>{
  render(<ConceptExperiment skill="sql.constraints" lessonId={lessonId}/>);
  fireEvent.change(await screen.findByLabelText(label),{target:{value:prediction}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
  expect(screen.getByRole("status")).toHaveTextContent(result);
});
it("lets the learner repair an update anomaly by changing storage design",async()=>{
  render(<ConceptExperiment skill="sql.normalization" lessonId="kinetic.dbms.004.v1"/>);
  fireEvent.change(await screen.findByLabelText("Predict conflicting student IDs count"),{target:{value:"1"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  fireEvent.change(screen.getByLabelText("Storage design"),{target:{value:"normalized"}});
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Predict conflicting student IDs count"),{target:{value:"0"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Dependency conflicts: 0");
  expect(screen.getByLabelText("Authored source with current line highlighted")).toHaveTextContent("UPDATE Student SET name");
});
it("does not silently present a hypothetical dirty read as PostgreSQL behavior",async()=>{
  render(<ConceptExperiment skill="sql.acid_transactions" lessonId="kinetic.dbms.014.v1"/>);
  fireEvent.change(await screen.findByLabelText("Visibility model"),{target:{value:"hypothetical dirty"}});
  fireEvent.change(screen.getByLabelText("Predict what T2 reads"),{target:{value:"70"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  fireEvent.click(screen.getByRole("button",{name:"Next"}));
  fireEvent.click(screen.getByRole("button",{name:"Next"}));
  expect(screen.getByText(/It is not PostgreSQL behavior/)).toBeInTheDocument();
});

it("predicts a real PostgreSQL reread, compares isolation levels, and exposes the recorded source",async()=>{
  render(<ConceptExperiment skill="dbms.isolation" lessonId="kinetic.dbms.extension.058.v3"/>);
  const prediction=await screen.findByLabelText("Predict T1’s second value");
  fireEvent.change(prediction,{target:{value:"20"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("T1 reread: 20");
  expect(screen.getByText(/each statement and response was observed in a disposable database/)).toBeInTheDocument();
  expect(screen.getByLabelText("Authored source with current line highlighted")).toHaveTextContent("BEGIN ISOLATION LEVEL READ COMMITTED");
  fireEvent.change(screen.getByLabelText("Recorded schedule"),{target:{value:"repeatable read"}});
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
  fireEvent.change(prediction,{target:{value:"10"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
  expect(screen.getByRole("status")).toHaveTextContent("T1 reread: 10");
  expect(screen.getByLabelText("Compare experiments")).toHaveTextContent("20 → 10");
  expect(screen.getByLabelText("Authored source with current line highlighted")).toHaveTextContent("BEGIN ISOLATION LEVEL REPEATABLE READ");
});

it("shows a captured PostgreSQL index plan beside the nested-loop model",async()=>{
  render(<ConceptExperiment skill="dbms.join_strategy" lessonId="kinetic.dbms.extension.074.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict joined rows"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Joined rows: 3");
  expect(screen.getByText(/fixed synthetic reference query/)).toBeInTheDocument();
  expect(screen.getByLabelText("Authored source with current line highlighted")).toHaveTextContent("SELECT p.id,c.id FROM parents p JOIN children c");
  fireEvent.change(screen.getByRole("slider",{name:"Jump to illustration step"}),{target:{value:"3"}});
  expect(screen.getByRole("table",{name:"Probe child matches in a nested-loop join"})).toHaveTextContent("Bitmap Index Scan");
  expect(screen.getByRole("table",{name:"Probe child matches in a nested-loop join"})).toHaveTextContent("children_parent_id_idx");
});
