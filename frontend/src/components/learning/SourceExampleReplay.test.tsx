import {afterEach,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import SourceExampleReplay from "./SourceExampleReplay";
afterEach(cleanup);
const model={version:"source-example-v1",execution_verified:false,frames:[
  {layout:"array",caption:"Starting input",cells:[{label:"x",value:"2"}]},
  {layout:"array",caption:"Expected state",cells:[{label:"x",value:"3"}]},
]};
it("requires a prediction before revealing the source replay",()=>{
  render(<SourceExampleReplay model={model}/>);
  expect(screen.queryByText("Starting input")).toBeNull();
  expect(screen.getByRole("button",{name:"Compare with the example"})).toBeDisabled();
  fireEvent.change(screen.getByLabelText("Predict before replay"),{target:{value:"x increases by one"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare with the example"}));
  expect(screen.getByText("Starting input")).toBeVisible();
  fireEvent.click(screen.getByRole("button",{name:"Next"}));
  expect(screen.getByText("Expected state")).toBeVisible();
  expect(screen.getByLabelText("Predict before replay")).toHaveAttribute("readonly");
});
it("clears prediction and exposure when the source sequence changes",()=>{
  const {rerender}=render(<SourceExampleReplay model={model}/>);
  fireEvent.change(screen.getByLabelText("Predict before replay"),{target:{value:"3"}});
  fireEvent.click(screen.getByRole("button",{name:"Compare with the example"}));
  rerender(<SourceExampleReplay model={{...model,frames:model.frames.map(frame=>({...frame,caption:"New "+frame.caption}))}}/>);
  expect(screen.getByLabelText("Predict before replay")).toHaveValue("");
  expect(screen.queryByText("New Starting input")).toBeNull();
});
