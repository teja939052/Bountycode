// @vitest-environment jsdom
import {afterEach,describe,expect,it,vi} from "vitest";
import {act,cleanup,fireEvent,render,screen,within} from "@testing-library/react";
import VisualReplay from "./VisualReplay";
afterEach(()=>{cleanup();vi.useRealTimers();});
const frames=[
  {layout:"array" as const,caption:"Initial input",cells:[{label:"index 0",value:"4"}]},
  {layout:"array" as const,caption:"Update state",cells:[{label:"index 0",value:"7"}],source_line:2}
];
describe("VisualReplay",()=>{
  it("supports keyboard stepping, seeking and playback without capturing child controls",()=>{
    render(<VisualReplay frames={frames} title="Trace"/>);
    expect(document.querySelector('[role="tablist"][aria-label="Notebook view"]')).toBeNull();
    const player=screen.getByRole("group",{name:"Replay keyboard controls"});
    fireEvent.keyDown(player,{key:"End"});
    expect(screen.getByText("Update state")).toBeVisible();
    fireEvent.keyDown(player,{key:"Home"});
    expect(screen.getByText("Initial input")).toBeVisible();
    fireEvent.keyDown(player,{key:"ArrowRight"});
    expect(screen.getByText("Update state")).toBeVisible();
    fireEvent.keyDown(player,{key:"ArrowLeft"});
    fireEvent.keyDown(player,{key:" "});
    expect(screen.getByRole("button",{name:"Pause"})).toBeVisible();
    fireEvent.keyDown(player,{key:" "});
    expect(screen.getByRole("button",{name:"Play"})).toBeVisible();
    fireEvent.keyDown(screen.getByRole("slider"),{key:"End"});
    expect(screen.getByText("Initial input")).toBeVisible();
  });
  it("moves between source-linked states and supports jumping",()=>{
    render(<VisualReplay frames={frames} title="Trace" source={"x = 4\nx += 3"}/>);
    expect(document.querySelector('[role="tablist"][aria-label="Notebook view"]')).toBeTruthy();
    expect(screen.getByText("Initial input")).toBeTruthy();
    fireEvent.click(screen.getByRole("button",{name:"Next"}));
    expect(screen.getByText("Update state")).toBeTruthy();
    expect(screen.getByText("Changed · index 0: 4 → 7")).toBeTruthy();
    expect(screen.getByText("x += 3").closest("span")?.getAttribute("data-active")).toBe("true");
    fireEvent.click(screen.getByRole("tab",{name:"Source",hidden:true}));
    expect(screen.getByRole("tab",{name:"Source",hidden:true}).getAttribute("aria-selected")).toBe("true");
    expect(screen.getByText("Step 2 of 2")).toBeTruthy();
    fireEvent.click(screen.getByRole("tab",{name:"State",hidden:true}));
    expect(screen.getByRole("tab",{name:"State",hidden:true}).getAttribute("aria-selected")).toBe("true");
    expect(screen.getByText("Step 2 of 2")).toBeTruthy();
    fireEvent.keyDown(screen.getByRole("tab",{name:"State",hidden:true}),{key:"ArrowRight"});
    expect(screen.getByRole("tab",{name:"Source",hidden:true}).getAttribute("aria-selected")).toBe("true");
    expect(document.activeElement).toBe(screen.getByRole("tab",{name:"Source",hidden:true}));
    fireEvent.change(screen.getByRole("slider",{name:"Jump to illustration step"}),{target:{value:"0"}});
    expect(screen.getByText("Initial input")).toBeTruthy();
  });
  it("announces added and removed values rather than claiming no change",()=>{
    const changing=[
      {layout:"array" as const,caption:"Before",cells:[{label:"old",value:"A"},{label:"same",value:"1"}]},
      {layout:"array" as const,caption:"After",cells:[{label:"same",value:"1"},{label:"new",value:"B"}]},
    ];
    render(<VisualReplay frames={changing} title="Trace"/>);
    fireEvent.click(screen.getByRole("button",{name:"Next"}));
    expect(screen.getByText(/new: added B/)).toHaveTextContent("old: removed A");
    expect(screen.queryByText("No value changed in this step")).toBeNull();
    fireEvent.click(screen.getByRole("button",{name:"Previous"}));
    expect(screen.getByText("Starting state")).toBeTruthy();
  });
  it("only offers hints supplied by the server",()=>{
    const {rerender}=render(<VisualReplay frames={frames} title="Problem"/>);
    expect(screen.queryByRole("button",{name:"Hint 1"})).toBeNull();
    rerender(<VisualReplay frames={frames} title="Problem" extra={[[{...frames[0],caption:"Hint state"}]]}/>);
    fireEvent.click(screen.getByRole("button",{name:"Hint 1"}));
    expect(screen.getByText("Hint state")).toBeTruthy();
  });
  it("keeps an original hint slot selected if an earlier slot becomes available",()=>{
    const hint2=[{...frames[0],caption:"Second hint"}];
    const {rerender}=render(<VisualReplay frames={frames} title="Problem" extra={[null,hint2]}/>);
    fireEvent.click(screen.getByRole("button",{name:"Hint 2"}));
    rerender(<VisualReplay frames={frames} title="Problem" extra={[[{...frames[0],caption:"First hint"}],hint2]}/>);
    expect(screen.getByText("Second hint")).toBeTruthy();
    expect(screen.getByRole("button",{name:"Hint 2"}).getAttribute("aria-pressed")).toBe("true");
    rerender(<VisualReplay frames={frames} title="Problem" extra={[[{...frames[0],caption:"First hint"}],null]}/>);
    expect(screen.getByText("Initial input")).toBeTruthy();
    rerender(<VisualReplay frames={frames} title="Problem" extra={[null,hint2]}/>);
    expect(screen.getByText("Initial input")).toBeTruthy();
  });
  it("reset cancels playback and returns to the exact initial frame",()=>{
    vi.useFakeTimers();
    render(<VisualReplay frames={frames} title="Trace"/>);
    fireEvent.click(screen.getByRole("button",{name:"Play"}));
    expect(screen.getByRole("button",{name:"Pause"})).toBeTruthy();
    fireEvent.click(screen.getByRole("button",{name:"Reset"}));
    act(()=>vi.advanceTimersByTime(4000));
    expect(screen.getByText("Initial input")).toBeTruthy();
    expect(screen.getByRole("button",{name:"Play"})).toBeTruthy();
    fireEvent.click(screen.getByRole("button",{name:"Next"}));
    fireEvent.click(screen.getByRole("button",{name:"Reset"}));
    expect(screen.getByText("Initial input")).toBeTruthy();
  });
  it("replaced equal-length sequences start clean and cancel old timers",()=>{
    vi.useFakeTimers();
    const {rerender}=render(<VisualReplay frames={frames} title="Trace"/>);
    fireEvent.click(screen.getByRole("button",{name:"Play"}));
    const replacement=[{...frames[0],caption:"New initial"},{...frames[1],caption:"New result"}];
    rerender(<VisualReplay frames={replacement} title="Trace"/>);
    act(()=>vi.advanceTimersByTime(4000));
    expect(screen.getByText("New initial")).toBeTruthy();
    expect(screen.queryByText("New result")).toBeNull();
    expect(screen.getByRole("button",{name:"Play"})).toBeTruthy();
  });

  it("pauses on a hidden document without skipping steps or auto-resuming",()=>{
    vi.useFakeTimers();
    let hidden=false;
    const visibility=vi.spyOn(document,"hidden","get").mockImplementation(()=>hidden);
    try {
      render(<VisualReplay frames={frames} title="Trace"/>);
      fireEvent.click(screen.getByRole("button",{name:"Play"}));
      hidden=true;
      fireEvent(document,new Event("visibilitychange"));
      act(()=>vi.advanceTimersByTime(4000));
      expect(screen.getByText("Initial input")).toBeVisible();
      hidden=false;
      fireEvent(document,new Event("visibilitychange"));
      act(()=>vi.advanceTimersByTime(4000));
      expect(screen.getByRole("button",{name:"Play"})).toBeVisible();
      expect(screen.getByText("Initial input")).toBeVisible();
      fireEvent.click(screen.getByRole("button",{name:"Play"}));
      act(()=>vi.advanceTimersByTime(800));
      expect(screen.getByText("Update state")).toBeVisible();
    } finally {visibility.mockRestore();}
  });
  it("keeps the speed selection and stops playback when changing groups",()=>{
    vi.useFakeTimers();
    render(<VisualReplay frames={frames} title="Trace" extra={[[{...frames[0],caption:"Hint start"},{...frames[1],caption:"Hint result"}]]}/>);
    fireEvent.change(screen.getByLabelText("Speed"),{target:{value:"2"}});
    fireEvent.click(screen.getByRole("button",{name:"Play"}));
    fireEvent.click(screen.getByRole("button",{name:"Hint 1"}));
    act(()=>vi.advanceTimersByTime(4000));
    expect(screen.getByText("Hint start")).toBeTruthy();
    expect((screen.getByLabelText("Speed") as HTMLSelectElement).value).toBe("2");
    expect(screen.getByRole("button",{name:"Play"})).toBeTruthy();
  });
  it("plays at 1.5×, pauses, and reverses an authored transition",()=>{
    vi.useFakeTimers();
    const third={...frames[1],caption:"Third state",cells:[{label:"index 0",value:"9"}]};
    render(<VisualReplay frames={[...frames,third]} title="Trace"/>);
    expect((screen.getByLabelText("Speed") as HTMLSelectElement).value).toBe("1.5");
    fireEvent.click(screen.getByRole("button",{name:"Play"}));
    act(()=>vi.advanceTimersByTime(799));
    expect(screen.getByText("Initial input")).toBeTruthy();
    act(()=>vi.advanceTimersByTime(1));
    expect(screen.getByText("Update state")).toBeTruthy();
    fireEvent.click(screen.getByRole("button",{name:"Pause"}));
    act(()=>vi.advanceTimersByTime(2000));
    expect(screen.getByText("Update state")).toBeTruthy();
    fireEvent.click(screen.getByRole("button",{name:"Previous"}));
    expect(screen.getByText("Initial input")).toBeTruthy();
  });
  it("renders table visuals supplied by the shared teaching frame adapter",()=>{
    render(<VisualReplay frames={[{layout:"relation",caption:"A changed relation.",cells:[],visuals:[{
      kind:"table",label:"Relation state",headers:["Key","Value"],rows:[["A","NULL"],["A","7"]],row_ids:["left-1","left-1"],stage:"After left join",
    }]}]} title="Relation"/>);
    const table=screen.getByRole("table",{name:"Relation state"});
    expect(within(table).getByText("After left join")).toBeTruthy();
    expect(within(table).getAllByText("A")).toHaveLength(2);
    expect(within(table).getByText("NULL")).toBeTruthy();
    expect(within(table).getByText("7")).toBeTruthy();
  });
  it("renders proportion bars and number lines with accessible numerical labels",()=>{
    render(<VisualReplay title="Quantitative models" frames={[{layout:"relation",caption:"Compare a part with its base.",cells:[],
      visual:{kind:"proportion_bar",label:"Requested share",base:240,percent:15},visuals:[{
        kind:"number_line",label:"Locate the comparison values",min:0,max:1,
        points:[{value:0,label:"zero"},{value:.5,label:"half",status:"focus"},{value:1,label:"whole",status:"comparison"}],
      }]}]}/>);
    expect(screen.getByRole("img",{name:"Requested share: 15% of 240"})).toBeTruthy();
    expect(screen.getByText("Whole amount").parentElement).toHaveTextContent("240");
    const line=screen.getByRole("img",{name:"Locate the comparison values: zero at 0, half at 0.5, whole at 1"});
    expect(within(line).getByText("half")).toBeTruthy();
    expect(line.querySelector('[data-status="focus"]')).toBeTruthy();
  });
});


it("shows active window cells and updates them while stepping",()=>{
 const windowFrames=[
  {layout:"array" as const,caption:"First",cells:[{label:"0",value:"1",active:true},{label:"1",value:"2",active:false}]},
  {layout:"array" as const,caption:"Second",cells:[{label:"0",value:"1",active:false},{label:"1",value:"2",active:true}]},
 ];
 render(<VisualReplay frames={windowFrames} title="Window"/>);
 expect(screen.getByText("0 · active").closest(".vr-cell")).toHaveAttribute("data-active","true");
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("1 · active").closest(".vr-cell")).toHaveAttribute("data-active","true");
 expect(screen.queryByText("0 · active")).toBeNull();
});

it("renders a compass orientation with an accessible direction and angle",()=>{
  render(<VisualReplay title="Arrow rotation" frames={[{layout:"timeline",caption:"After the third turn",cells:[{label:"Direction",value:"left"}],
    visual:{kind:"compass",label:"Arrow",orientation_degrees:270}}]}/>);
  expect(screen.getByRole("img",{name:"Arrow: arrow facing left, 270 degrees clockwise from up"})).toBeTruthy();
  expect(screen.getByText("W")).toBeTruthy();
});

it("renders bounded analytical growth as a labeled, non-timing comparison",()=>{
  render(<VisualReplay title="Complexity comparison" frames={[{layout:"relation",caption:"Compare two methods",cells:[],visual:{
    kind:"analytical_growth",label:"Analytical work for full-range queries",unit:"operations",focus:4,
    series:[
      {name:"Direct scan",formula:"q × n",points:[{n:1,value:2},{n:4,value:8}]},
      {name:"Prefix table",formula:"n + q",points:[{n:1,value:3},{n:4,value:6}]},
    ],
  }}]}/>);
  expect(screen.getByRole("img",{name:/Analytical work for full-range queries.*Direct scan: 8 at n=4/})).toBeTruthy();
  expect(screen.getByText("Analytical model · not measured time")).toBeTruthy();
});
