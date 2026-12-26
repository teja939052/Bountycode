// @vitest-environment jsdom
import {act,cleanup,render,screen,fireEvent} from "@testing-library/react";
import {afterEach,describe,expect,it,vi} from "vitest";
import {MemoryRouter,Route,Routes} from "react-router-dom";
import SolveProblem from "./SolveProblem";

const io=vi.hoisted(()=>({get:vi.fn(),detail:vi.fn()}));
vi.mock("../utils/publicContent.mjs",()=>({publicContent:{get:io.get}}));
vi.mock("../services/api",()=>({default:{questions:{getFull:io.detail}}}));
vi.mock("../components/ProblemDetail",()=>({default:()=> <div>Server problem detail</div>}));
vi.mock("../components/leetcode/LeetCodeEditorPanel",()=>({default:()=> <button>Submit code</button>}));

const statement={format:"code",id:"code.sample",title:"Public coding example",
  prompt:"Read the statement while the server loads.",
  neutral:{layout:"array",caption:"Initial array",cells:[{label:"0",value:"7"}]}};
function mount(){return render(<MemoryRouter initialEntries={["/solve/code.sample"]}>
  <Routes><Route path="/solve/:id" element={<SolveProblem/>}/></Routes>
</MemoryRouter>)}
afterEach(()=>{cleanup();io.get.mockReset();io.detail.mockReset()});

describe("coding CDN preview",()=>{
  it("renders the statement and visual before the server responds, but not the editor",async()=>{
    io.get.mockResolvedValue({...statement,neutral_sequence:[statement.neutral,{...statement.neutral,caption:"Second array view"}]});
    let confirm!: (value:unknown)=>void;
    io.detail.mockReturnValue(new Promise(resolve=>{confirm=resolve}));
    mount();
    expect(await screen.findByText(statement.prompt)).toBeVisible();
    expect(screen.getByText("Initial array")).toBeVisible();
    fireEvent.click(screen.getByRole("button",{name:"Next view"}));
    expect(screen.getByText("Second array view")).toBeVisible();
    expect(screen.queryByRole("button",{name:"Submit code"})).toBeNull();
    expect(io.get).toHaveBeenCalledWith("question","code.sample");
    await act(async()=>confirm({id:"code.sample",title:"Server-confirmed problem"}));
    expect(await screen.findByRole("button",{name:"Submit code"})).toBeInTheDocument();
    expect(screen.queryByText(statement.prompt)).toBeNull();
  });
  it("does not open a workspace when the server rejects the question",async()=>{
    io.get.mockResolvedValue(statement);
    let reject!: (error:Error)=>void;
    io.detail.mockReturnValue(new Promise((_,r)=>{reject=r}));
    mount();
    expect(await screen.findByText(statement.prompt)).toBeVisible();
    await act(async()=>reject(Error("not available")));
    expect(await screen.findByText("Problem not found")).toBeVisible();
    expect(screen.queryByRole("button",{name:"Submit code"})).toBeNull();
    expect(screen.queryByText(statement.prompt)).toBeNull();
  });
});
