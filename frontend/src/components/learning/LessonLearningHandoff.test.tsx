// @vitest-environment jsdom
import {afterEach,expect,it,vi} from "vitest";
import {act,cleanup,render,screen,waitFor} from "@testing-library/react";
import {MemoryRouter} from "react-router-dom";
import {lessonsApi,type LessonLearningContext} from "../../services/api/lessons";
import LessonLearningHandoff from "./LessonLearningHandoff";
vi.mock("./NextMission",()=>({default:()=>null}));
vi.mock("../../services/api/lessons",()=>({lessonsApi:{learningContext:vi.fn()}}));
afterEach(()=>{cleanup();vi.resetAllMocks();});
const available:LessonLearningContext={skill_id:"java.loops",status:"available",assessment_available:2,mastery:null,open_repair_count:1};
const unavailable:LessonLearningContext={skill_id:null,status:"unmapped",assessment_available:0,mastery:null,open_repair_count:0};
function deferred(){
 let resolve!:(value:LessonLearningContext)=>void;
 const promise=new Promise<LessonLearningContext>(done=>{resolve=done});
 return {promise,resolve};
}
it("invalidates old links on lesson changes and ignores a late response",async()=>{
 const old=deferred(),pending=deferred();
 vi.mocked(lessonsApi.learningContext).mockResolvedValueOnce(available).mockReturnValueOnce(old.promise).mockReturnValueOnce(pending.promise);
 const view=(slug:string)=><MemoryRouter><LessonLearningHandoff lessonSlug={slug} saved/></MemoryRouter>;
 const {rerender}=render(view("first"));
 expect(await screen.findByRole("link",{name:/Start or resume independent check/})).toHaveAttribute("href","/prepare/assessment/java.loops");
 rerender(view("second"));
 expect(screen.queryByRole("link",{name:/Start or resume independent check/})).toBeNull();
 rerender(view("third"));
 await act(async()=>old.resolve(available));
 expect(screen.queryByRole("link",{name:/Start or resume independent check/})).toBeNull();
 await act(async()=>pending.resolve(unavailable));
 expect(screen.getByText("A canonical assessment mapping is not available for this lesson.")).toBeVisible();
 expect(vi.mocked(lessonsApi.learningContext).mock.calls[1][1]?.aborted).toBe(true);
});
it("refreshes the actual handoff after formative progress becomes saved",async()=>{
 vi.mocked(lessonsApi.learningContext).mockResolvedValueOnce(unavailable).mockResolvedValueOnce(available);
 const view=(saved:boolean)=><MemoryRouter><LessonLearningHandoff lessonSlug="same" saved={saved}/></MemoryRouter>;
 const {rerender}=render(view(false));
 expect(await screen.findByText("A canonical assessment mapping is not available for this lesson.")).toBeVisible();
 rerender(view(true));
 expect(screen.queryByText("A canonical assessment mapping is not available for this lesson.")).toBeNull();
 await waitFor(()=>expect(screen.getByRole("link",{name:/Start or resume independent check/})).toBeVisible());
 expect(vi.mocked(lessonsApi.learningContext)).toHaveBeenCalledTimes(2);
});


it("uses the server's WINDOW skill and does not offer assessments for a preview",async()=>{
 vi.mocked(lessonsApi.learningContext).mockResolvedValueOnce({skill_id:"dsa.sliding_window",status:"preview_only",assessment_available:0,mastery:null,open_repair_count:0});
 render(<MemoryRouter><LessonLearningHandoff lessonSlug="kinetic.dsa.pattern.sliding-window.02.v3" saved={false}/></MemoryRouter>);
 expect(await screen.findByText(/independent checks are not attached to draft content/i)).toBeVisible();
 expect(screen.queryByRole("link",{name:/Start or resume independent check/})).toBeNull();
});
