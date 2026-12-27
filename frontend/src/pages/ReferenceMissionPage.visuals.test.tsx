import {afterEach,expect,it,vi} from "vitest";
import {cleanup,fireEvent,render,screen} from "@testing-library/react";
import {MemoryRouter,Route,Routes} from "react-router-dom";
import ReferenceMissionPage from "./ReferenceMissionPage";

const io=vi.hoisted(()=>({request:vi.fn()}));
vi.mock("../services/api/request",()=>({requestWithRetry:io.request}));
const question={id:"curated-fixture",version:"v1",question:"Find the next value: 4, 8, 12.",code:"",title:"Practice sequence",
 options:[{id:"A",text:"Sixteen"},{id:"B",text:"Twenty"}],hints:["Look at differences"],datasets:[],examples:[]};
const reference={id:question.id,version:question.version,answer:"Sixteen",answer_key:"A",explanation:"The difference remains four. Add four to the last value.",reference_implementations:{},reference_code:""};
function mount(){
 return render(<MemoryRouter initialEntries={["/reference/curated-fixture"]}><Routes><Route path="/reference/:itemId" element={<ReferenceMissionPage/>}/></Routes></MemoryRouter>);
}
afterEach(()=>{cleanup();io.request.mockReset()});
it("shows question-only illustration before reveal and exact reference comparison afterwards",async()=>{
 io.request.mockImplementation((url:string)=>Promise.resolve(url.endsWith("/answer")?reference:question));
 mount();
 expect(await screen.findByLabelText("Values from the source")).toBeVisible();
 expect(screen.queryByLabelText("Source option comparison")).toBeNull();
 expect(screen.queryByText("The difference remains four.")).toBeNull();
 fireEvent.click(screen.getByRole("radio",{name:"Twenty"}));
 fireEvent.click(screen.getByRole("button",{name:"Reveal reference"}));
 expect(await screen.findByLabelText("Source option comparison")).toBeVisible();
 expect(screen.getByText("Your choice")).toBeVisible();
 expect(screen.getByText("Source answer")).toBeVisible();
 expect(screen.getByText("The difference remains four.")).toBeVisible();
 fireEvent.click(screen.getByRole("button",{name:"Next"}));
 expect(screen.getByText("Add four to the last value.")).toBeVisible();
});
it("refuses mismatched reference versions without showing any answer visuals",async()=>{
 io.request.mockImplementation((url:string)=>Promise.resolve(url.endsWith("/answer")?{...reference,version:"other"}:question));
 mount();
 fireEvent.click(await screen.findByRole("button",{name:"Reveal reference"}));
 expect(await screen.findByRole("alert")).toHaveTextContent("Reference version changed");
 expect(screen.queryByLabelText("Source option comparison")).toBeNull();
});
