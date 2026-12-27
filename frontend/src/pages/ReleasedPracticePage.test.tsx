import {act,cleanup,fireEvent,render,screen} from "@testing-library/react";
import {afterEach,expect,it,vi} from "vitest";
import {MemoryRouter,Route,Routes} from "react-router-dom";
import ReleasedPracticePage from "./ReleasedPracticePage";
import type {PracticeView} from "../services/api/releasedPractice";

const mock=vi.hoisted(()=>({get:vi.fn(),start:vi.fn(),answer:vi.fn(),hint:vi.fn()}));
vi.mock("../utils/publicContent.mjs",()=>({publicContent:{get:mock.get}}));
vi.mock("../services/api/releasedPractice",()=>({releasedPracticeApi:mock}));
vi.mock("../components/learning/CresnelDoubts",()=>({default:()=>null}));
vi.mock("../components/learning/NextMission",()=>({default:()=>null}));
afterEach(()=>{cleanup();vi.clearAllMocks();});

it("shows CDN neutral sequence while waiting, then replaces it with authoritative encounter visuals",async()=>{
 const initial={layout:"relation",caption:"Public starting state",cells:[{label:"value",value:"1"}]};
 const next={...initial,caption:"Public second state"};
 mock.get.mockResolvedValue({prompt:"Public question",options:["A","B"],neutral:initial,neutral_sequence:[initial,next]});
 let resolve!: (value:PracticeView)=>void;
 mock.start.mockReturnValue(new Promise<PracticeView>(r=>{resolve=r}));
 render(<MemoryRouter initialEntries={["/prepare/practice/q"]}><Routes><Route path="/prepare/practice/:questionId" element={<ReleasedPracticePage/>}/></Routes></MemoryRouter>);
 await screen.findByText("Public question");
 expect(screen.queryByRole("radio")).toBeNull();
 expect(screen.queryByRole("button",{name:"Reveal next hint"})).toBeNull();
 fireEvent.click(screen.getByRole("button",{name:"Next view"}));
 expect(screen.getByText("Public second state")).toBeTruthy();
 await act(async()=>resolve({session_id:"s",question:{id:"q",version:"2",encounter_id:"s",prompt:"Server question",format:"single",options:[{id:"0",text:"A"},{id:"1",text:"B"}]},
  hints:[],hints_remaining:0,result:null,mode:"formative",verified_completion:false,
  visuals:{neutral:{layout:"array",caption:"Server state",cells:[{label:"value",value:"2"}]},hints:[]}}));
 expect(screen.getByText("Server question")).toBeTruthy();
 expect(screen.getByText("Server state")).toBeTruthy();
 expect(screen.queryByText("Public second state")).toBeNull();
 expect(screen.getAllByRole("radio")).toHaveLength(2);
 expect(mock.answer).not.toHaveBeenCalled();
});
