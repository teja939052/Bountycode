import {describe,it,expect,vi,beforeEach} from "vitest";
import {requestWithRetry} from "./request";
import {experienceApi} from "./experience";
vi.mock("./request",()=>({requestWithRetry:vi.fn()}));
const request=vi.mocked(requestWithRetry);
const evidence={skills:[],reviews_due:0,completed_missions:null,independent_attempts:0,as_of:"2026-12-06",repairs:[]};
describe("consolidated experience adapter",()=>{
 beforeEach(()=>vi.resetAllMocks());
 it("persists advisory profile settings via the existing endpoint",async()=>{
   request.mockResolvedValueOnce({revision:1});
   await experienceApi.execute({kind:"update_profile",revision:0,language:"python",targets:[],weekday_minutes:[30,30,30,30,30,0,0],academic_year:2,experience_level:"beginner"},"op");
   const [,options]=request.mock.calls[0];
   expect(JSON.parse(String(options?.body))).toMatchObject({academic_year:2,experience_level:"beginner"});
 });
 it("includes only explicitly released lessons in the selected language",async()=>{
   request.mockResolvedValueOnce(evidence).mockResolvedValueOnce({lessons:[
     {id:"a",language:"python",released:true},{id:"b",language:"java",released:true},
     {id:"c",language:"python",released:false},{id:"d",language:"python"},
     {id:"e",released:true}
   ]}).mockResolvedValueOnce({language:"python"});
   const screen=await experienceApi.load({area:"journey"});
   expect(screen.kind).toBe("journey");
   if(screen.kind==="journey")expect(screen.lessons?.map(x=>x.id)).toEqual(["a","e"]);
 });
 it("keeps evidence visible when the lesson catalog is unavailable",async()=>{
   request.mockResolvedValueOnce(evidence).mockRejectedValueOnce(new Error("offline")).mockResolvedValueOnce({language:"python"});
   expect(await experienceApi.load({area:"journey"})).toMatchObject({kind:"journey",skills:[],lesson_catalog_error:true});
 });
});
