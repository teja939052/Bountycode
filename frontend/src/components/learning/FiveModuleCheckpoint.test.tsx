// @vitest-environment jsdom
import {afterEach,describe,expect,it,vi} from "vitest";
import {cleanup,fireEvent,render,screen,waitFor} from "@testing-library/react";
import {MemoryRouter} from "react-router-dom";
import FiveModuleCheckpoint from "./FiveModuleCheckpoint";
const check=vi.hoisted(()=>vi.fn());
vi.mock("../../services/api",()=>({default:{lessons:{formativeCheck:check}}}));
afterEach(()=>{cleanup();check.mockReset();});
describe("FiveModuleCheckpoint",()=>{
  it("submits each module through the existing formative endpoint",async()=>{
    check.mockResolvedValue({passed:true,score:100,results:[{index:0,correct:true,explanation:"Reviewed"}]});
    const data={group_id:"group",mode:"formative" as const,preview_only:true,
      modules:Array.from({length:5},(_,i)=>({lesson_id:"lesson"+i,title:"Lesson "+i,questions:[{prompt:"Question "+i,options:["A","B"]}]}))};
    render(<MemoryRouter><FiveModuleCheckpoint data={data}/></MemoryRouter>);
    fireEvent.click(screen.getByRole("button",{name:"Open checkpoint"}));
    for(const option of screen.getAllByRole("radio",{name:"A"}))fireEvent.click(option);
    expect(screen.getByText("5 of 5 questions answered")).toBeTruthy();
    fireEvent.click(screen.getByRole("button",{name:"Submit checkpoint"}));
    await waitFor(()=>expect(check).toHaveBeenCalledTimes(5));
    await waitFor(()=>expect(screen.getByText("5 of 5 module checks passed.")).toBeTruthy());
    expect(check.mock.calls[0][0]).toEqual({lesson_id:"lesson0",answers:{"0":0}});
  });
});
