import {afterEach,expect,it,vi} from "vitest";
import {cleanup,render,screen} from "@testing-library/react";
import {MemoryRouter,Route,Routes,useLocation} from "react-router-dom";
import DailyChallengeEntry from "./DailyChallengeEntry";
const state=vi.hoisted(()=>({loading:false,data:null as null|{problem:{id:string}}}));
vi.mock("../hooks/useQuestions",()=>({useDailyChallenge:()=>({data:state.data,isLoading:state.loading})}));
afterEach(()=>{cleanup();state.loading=false;state.data={problem:{id:"selected-question-42"}};});
function CurrentPath(){const location=useLocation();return <p data-testid="path">{location.pathname}</p>;}
it("opens the exact question selected by the QuestionBank daily challenge query",async()=>{
 state.data={problem:{id:"selected-question-42"}};
 render(<MemoryRouter initialEntries={["/daily-challenge"]}><Routes><Route path="/daily-challenge" element={<DailyChallengeEntry/>}/><Route path="/solve/:id" element={<CurrentPath/>}/></Routes></MemoryRouter>);
 expect((await screen.findByTestId("path")).textContent).toBe("/solve/selected-question-42");
});
it("shows a recovery path when the selector has no question",()=>{
 state.data=null;
 render(<MemoryRouter initialEntries={["/daily-challenge"]}><DailyChallengeEntry/></MemoryRouter>);
 expect(screen.getByRole("heading",{name:"Daily challenge unavailable"})).toBeTruthy();
 expect(screen.getByRole("link",{name:"Back to question bank"}).getAttribute("href")).toBe("/question-bank");
});
