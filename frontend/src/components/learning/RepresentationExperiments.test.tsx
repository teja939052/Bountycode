import {afterEach,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import ConceptExperiment from "./ConceptExperiment";
afterEach(cleanup);
it.each([
  ["01","Predict the decimal value","345","Decimal value: 345"],
  ["02","Predict the decimal value","11","Decimal value: 11"],
  ["03","Predict the decimal value","47","Decimal value: 47"],
  ["04","Predict the UTF-8 byte count","7","UTF-8 bytes: 7"],
])("binds representation module %s to its own model",async(id,label,prediction,result)=>{
  render(<ConceptExperiment skill="coding.types" lessonId={`kinetic.beginner.absolute-data-representation.${id}.v3`}/>);
  fireEvent.change(await screen.findByLabelText(label),{target:{value:prediction}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched.");
  expect(screen.getByRole("status")).toHaveTextContent(result);
});
it("explains invalid binary digits and then recomputes from corrected input",async()=>{
  render(<ConceptExperiment skill="coding.types" lessonId="kinetic.beginner.absolute-data-representation.02.v3"/>);
  const digits=await screen.findByLabelText("Binary digits");
  fireEvent.change(digits,{target:{value:"102"}});
  fireEvent.change(screen.getByLabelText("Predict the decimal value"),{target:{value:"6"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("alert")).toHaveTextContent("digits valid in base 2");
  expect(digits).toHaveValue("102");
  fireEvent.change(digits,{target:{value:"00011"}});
  fireEvent.change(screen.getByLabelText("Predict the decimal value"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("Prediction matched. Decimal value: 3");
});
it("keeps the UTF-8 byte count distinct from JavaScript UTF-16 length",async()=>{
  render(<ConceptExperiment skill="coding.types" lessonId="kinetic.beginner.absolute-data-representation.04.v3"/>);
  const text=await screen.findByLabelText("Text to encode");
  fireEvent.change(text,{target:{value:"😀"}});
  fireEvent.change(screen.getByLabelText("Predict the UTF-8 byte count"),{target:{value:"4"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("UTF-8 bytes: 4");
  expect(screen.getByText("U+1F600")).toBeVisible();
  expect(screen.getByText("F0 9F 98 80")).toBeVisible();
  fireEvent.change(text,{target:{value:""}});
  fireEvent.change(screen.getByLabelText("Predict the UTF-8 byte count"),{target:{value:"0"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("UTF-8 bytes: 0");
});

it("compares actual consecutive runs only after a new prediction, and restores cleanly",async()=>{
  render(<ConceptExperiment skill="coding.types" lessonId="kinetic.beginner.absolute-data-representation.02.v3"/>);
  const digits=await screen.findByLabelText("Binary digits");
  const prediction=screen.getByLabelText("Predict the decimal value");
  fireEvent.change(digits,{target:{value:"11"}});
  fireEvent.change(prediction,{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  fireEvent.change(digits,{target:{value:"100"}});
  expect(screen.queryByRole("region",{name:"Compare experiments"})).toBeNull();
  fireEvent.change(prediction,{target:{value:"5"}});
  fireEvent.click(screen.getByRole("button",{name:"Build and compare trace"}));
  expect(screen.getByRole("status")).toHaveTextContent("You predicted 5. Decimal value: 4");
  expect(screen.getByRole("region",{name:"Compare experiments"})).toHaveTextContent("11 → 100");
  expect(screen.getByRole("region",{name:"Compare experiments"})).toHaveTextContent("3 → 4");
  fireEvent.click(screen.getByRole("button",{name:"Restore example"}));
  expect(screen.queryByRole("region",{name:"Compare experiments"})).toBeNull();
  expect(prediction).toHaveValue("");
});
