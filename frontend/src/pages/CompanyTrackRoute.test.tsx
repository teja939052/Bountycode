import {afterEach,expect,it,vi} from "vitest";
import {cleanup,render,screen,waitFor} from "@testing-library/react";
import {MemoryRouter,Route,Routes} from "react-router-dom";
import CompanyTrackPage from "./CompanyTrack";
import {tracksApi} from "../services/api/tracks";
vi.mock("../services/api/tracks",()=>({tracksApi:{overview:vi.fn()}}));
afterEach(()=>{cleanup();vi.clearAllMocks();});
it("loads the requested company slug from the canonical track overview contract",async()=>{
 vi.mocked(tracksApi.overview).mockResolvedValue({
  company:"infosys",structure:null,track:"",verified_only:false,provenance_note:"",
  foundation:{sections:[]},advanced_coding:{total:0,solved:0,problems:[]},
  readiness:{foundation:{solved:0,total:0},coding:{solved:0,total:0},overall_percent:0,sections:[],next_up_id:null,weakest_section:null,weakest_title:null},
 });
 render(<MemoryRouter initialEntries={["/company-tracks/infosys"]}><Routes>
  <Route path="/company-tracks/:company" element={<CompanyTrackPage/>}/>
 </Routes></MemoryRouter>);
 await waitFor(()=>expect(tracksApi.overview).toHaveBeenCalledWith("infosys"));
 expect(await screen.findByRole("heading",{name:"Infosys Placement Track"})).toBeTruthy();
});
