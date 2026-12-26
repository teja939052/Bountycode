// @vitest-environment jsdom
import {afterEach,describe,expect,it} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import VisualReplay from "./VisualReplay";
afterEach(cleanup);
const frames=[
  {layout:"array" as const,caption:"Initial input",cells:[{label:"index 0",value:"4"}]},
  {layout:"array" as const,caption:"Update state",cells:[{label:"index 0",value:"7"}],source_line:2}
];
describe("VisualReplay",()=>{
  it("moves between source-linked states and supports jumping",()=>{
    render(<VisualReplay frames={frames} title="Trace" source={"x = 4\nx += 3"}/>);
    expect(screen.getByText("Initial input")).toBeTruthy();
    fireEvent.click(screen.getByRole("button",{name:"Next"}));
    expect(screen.getByText("Update state")).toBeTruthy();
    expect(screen.getByText("Changed · index 0: 4 → 7")).toBeTruthy();
    expect(screen.getByText("x += 3").closest("span")?.getAttribute("data-active")).toBe("true");
    fireEvent.change(screen.getByRole("slider",{name:"Jump to illustration step"}),{target:{value:"0"}});
    expect(screen.getByText("Initial input")).toBeTruthy();
  });
  it("only offers hints supplied by the server",()=>{
    const {rerender}=render(<VisualReplay frames={frames} title="Problem"/>);
    expect(screen.queryByRole("button",{name:"Hint 1"})).toBeNull();
    rerender(<VisualReplay frames={frames} title="Problem" extra={[[{...frames[0],caption:"Hint state"}]]}/>);
    fireEvent.click(screen.getByRole("button",{name:"Hint 1"}));
    expect(screen.getByText("Hint state")).toBeTruthy();
  });
});
