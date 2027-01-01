import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {afterEach,expect,it} from "vitest";
import ConceptExperiment from "./ConceptExperiment";
afterEach(cleanup);
it.each([
  ["011","Predict balances A,B","15,20","Balances A,B: 15,20"],
  ["012","Predict Account.created","3","Accounts constructed: 3"],
  ["013","Predict balances A,B","10,25","Balances A,B: 10,25"],
  ["014","Predict the final balance","50","Final balance: 50"],
  ["015","Predict allowed or blocked","allowed","Modeled access: allowed"],
])("binds OOP module %s to editable source-synchronized prediction",async(id,label,prediction,result)=>{
  render(<ConceptExperiment skill="coding.classes" lessonId={`kinetic.oop.extension.${id}.v3`}/>);
  fireEvent.change(await screen.findByLabelText(label),{target:{value:prediction}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
  expect(screen.getByRole("status")).toHaveTextContent(result);
  expect(screen.getByLabelText("Authored source with current line highlighted")).toHaveTextContent("class Main");
});
it("reveals an invariant-breaking direct withdrawal and clears stale results on edit",async()=>{
  render(<ConceptExperiment skill="coding.classes" lessonId="kinetic.oop.extension.014.v3"/>);
  fireEvent.change(await screen.findByLabelText("Update method"),{target:{value:"direct"}});
  fireEvent.change(screen.getByLabelText("Predict the final balance"),{target:{value:"-20"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Final balance: -20");
  fireEvent.click(screen.getByRole("button",{name:"Next"}));
  expect(screen.getByText("broken")).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Update method"),{target:{value:"guarded"}});
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
  expect(screen.getByLabelText("Predict the final balance")).toHaveValue("");
});
it("keeps unsupported access rules editable and explains the valid choices",async()=>{
  render(<ConceptExperiment skill="coding.encapsulation" lessonId="kinetic.oop.extension.015.v3"/>);
  fireEvent.change(await screen.findByLabelText("Getter visibility"),{target:{value:"protected"}});
  fireEvent.change(screen.getByLabelText("Predict allowed or blocked"),{target:{value:"allowed"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("alert")).toHaveTextContent("Choose public or private");
  expect(screen.getByLabelText("Getter visibility")).toHaveValue("protected");
});

it("moves the receiver reference without merging the object identities",async()=>{
  render(<ConceptExperiment skill="coding.classes" lessonId="kinetic.oop.extension.013.v3"/>);
  fireEvent.change(await screen.findByLabelText("Predict balances A,B"),{target:{value:"10,25"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  fireEvent.click(screen.getByRole("button",{name:"Next"}));
  expect(screen.getByRole("img",{name:"Connections. target to b"})).toBeInTheDocument();
  fireEvent.change(screen.getByLabelText("Receiver object"),{target:{value:"a"}});
  fireEvent.change(screen.getByLabelText("Predict balances A,B"),{target:{value:"15,20"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  fireEvent.click(screen.getByRole("button",{name:"Next"}));
  expect(screen.getByRole("img",{name:"Connections. target to a"})).toBeInTheDocument();
});
