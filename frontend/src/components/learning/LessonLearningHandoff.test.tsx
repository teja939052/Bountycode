import {render,screen,cleanup} from '@testing-library/react';
import {MemoryRouter} from 'react-router-dom';
import {afterEach,describe,it,expect,vi} from 'vitest';
import LessonLearningHandoff from './LessonLearningHandoff';
import {lessonsApi,type LessonLearningContext} from '../../services/api/lessons';
vi.mock('./NextMission',()=>({default:()=>null}));
vi.mock('../../services/api/lessons',()=>({lessonsApi:{learningContext:vi.fn()}}));
afterEach(cleanup);
const context:LessonLearningContext={skill_id:"coding.variables",status:"no_released_check",assessment_available:0,mastery:null,open_repair_count:0,
 checkpoint:{group_id:"five",status:"coverage_gap",passed_modules:1,modules:[
 {lesson_id:"one",skill_id:"coding.variables",title:"First",available:0,status:"passed"},
 {lesson_id:"two",skill_id:"coding.variables",title:"Second",available:0,status:"fresh_check_needed"},
 {lesson_id:"three",skill_id:"coding.variables",title:"Third",available:1,status:"available"},
 {lesson_id:"four",skill_id:"coding.variables",title:"Fourth",available:0,status:"unreleased"},
 {lesson_id:"five",skill_id:"coding.variables",title:"Fifth",available:0,status:"no_eligible_check"}]}};
describe("checkpoint evidence handoff",()=>{
 it("keeps passed checks visible and only links eligible checks",async()=>{
  vi.mocked(lessonsApi.learningContext).mockResolvedValue(context);
  render(<MemoryRouter><LessonLearningHandoff lessonSlug="five" saved/></MemoryRouter>);
  expect(await screen.findByText("1 of 5 independent checks passed")).toBeTruthy();
  expect(screen.getByText("First · Independent check passed")).toBeTruthy();
  expect(screen.getByText("Second · Fresh independent check needed")).toBeTruthy();
  expect(screen.getByText("Fourth · Awaiting review")).toBeTruthy();
  expect(screen.getAllByRole("link")).toHaveLength(1);
  expect(screen.getByRole("link",{name:"Third · 1 available"}).getAttribute("href")).toContain("lesson=three");
 });
 it("shows accepted concept history and the canonical next check kind",async()=>{
  vi.mocked(lessonsApi.learningContext).mockResolvedValue({...context,status:"available",checkpoint:null,
    concept_check_status:"passed",next_check_kind:"retention",assessment_available:1});
  render(<MemoryRouter><LessonLearningHandoff lessonSlug="five" saved/></MemoryRouter>);
  expect(await screen.findByText(/Independent concept check passed. Continue/)).toBeTruthy();
  expect(screen.getByRole("link",{name:/Start or resume delayed retrieval/})).toBeTruthy();
 });
 it("routes unfinished formative work back to the correct lesson, not an assessment",async()=>{
  vi.mocked(lessonsApi.learningContext).mockResolvedValue({...context,concept_check_status:"formative_required",checkpoint:{...context.checkpoint!,modules:context.checkpoint!.modules.map(m=>m.lesson_id==="five"?{...m,status:"formative_required",available:0}:m)}});
  render(<MemoryRouter><LessonLearningHandoff lessonSlug="five" saved={false}/></MemoryRouter>);
  expect(await screen.findByText(/Complete and save the lesson knowledge check/)).toBeTruthy();
  expect(screen.getByRole("link",{name:"Fifth · Complete lesson check"}).getAttribute("href")).toBe("/lessons/five");
  expect(screen.queryByRole("link",{name:/Independent concept challenge/})).toBeNull();
 });
 it("does not equate five passed checks with mastery",async()=>{
  vi.mocked(lessonsApi.learningContext).mockResolvedValue({...context,checkpoint:{...context.checkpoint!,status:"completed",passed_modules:5,modules:context.checkpoint!.modules.map(m=>({...m,status:"passed",available:0}))}});
  render(<MemoryRouter><LessonLearningHandoff lessonSlug="five" saved/></MemoryRouter>);
  expect(await screen.findByText("5 of 5 independent checks passed")).toBeTruthy();
  expect(screen.getByText(/does not by itself establish skill mastery/)).toBeTruthy();
  expect(screen.queryByRole("link")).toBeNull();
 });
});
