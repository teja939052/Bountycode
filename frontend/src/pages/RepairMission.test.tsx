import {afterEach,expect,it,vi} from 'vitest';
import {act,cleanup,fireEvent,render,screen} from '@testing-library/react';
import {Link,MemoryRouter,Route,Routes} from 'react-router-dom';
const request=vi.hoisted(()=>vi.fn());
vi.mock('../services/api/request',()=>({requestWithRetry:request}));
vi.mock('../components/learning/CognitiveRepair',()=>({default:()=> <p>Guided repair available</p>}));
import RepairMission from './RepairMission';
afterEach(()=>{cleanup();request.mockReset()});
it('ignores an old follow-up response after the learner opens another skill',async()=>{
 let finish!:(value:unknown)=>void;
 request.mockImplementation((url:string)=>{
  if(url.endsWith('/follow-up'))return new Promise(resolve=>{finish=resolve});
  if(url==='/api/v1/repair/missions')return Promise.resolve({missions:[
   {mission_id:'m1',skill_id:'java.loops',title:'Loop repair',description:null,status:'open',estimated_minutes:10},
   {mission_id:'m2',skill_id:'sql.left_join',title:'Join repair',description:null,status:'open',estimated_minutes:10},
  ]});
  return Promise.resolve({lessons:[]});
 });
 render(<MemoryRouter initialEntries={['/repair/java.loops']}>
  <Link to="/repair/sql.left_join">Open SQL repair</Link>
  <Routes><Route path="/repair/:skillId" element={<RepairMission/>}/><Route path="/prepare/assessment/:skillId" element={<p>Old assessment opened</p>}/></Routes>
 </MemoryRouter>);
 await screen.findByText('Loop repair');
 fireEvent.click(screen.getByRole('button',{name:'Start independent follow-up'}));
 fireEvent.click(screen.getByRole('link',{name:'Open SQL repair'}));
 expect(await screen.findByText('Join repair')).toBeVisible();
 await act(async()=>finish({session_id:'old-session',repair_mission_id:'m1'}));
 expect(screen.queryByText('Old assessment opened')).toBeNull();
 expect(screen.getByText('Join repair')).toBeVisible();
});
it('keeps the recorded repair accessible when the lesson catalog is unavailable',async()=>{
 request.mockImplementation(async(url:string)=>{if(url==='/api/v1/repair/missions')return {missions:[{mission_id:'m1',skill_id:'java.loops',title:'Loop repair',description:null,status:'open',estimated_minutes:10}],verified_retest_enabled:false};throw new Error('offline')});
 render(<MemoryRouter initialEntries={['/repair/java.loops']}><Routes><Route path="/repair/:skillId" element={<RepairMission/>}/></Routes></MemoryRouter>);
 expect(await screen.findByText('Loop repair')).toBeInTheDocument();
 expect(await screen.findByRole('alert')).toHaveTextContent('Lessons could not be loaded');
 expect(screen.getByText('Guided repair available')).toBeInTheDocument();
 expect(screen.queryByText('No lesson is currently available for this skill.')).not.toBeInTheDocument();
});
it('explains when the backend has not enabled a repair-specific verified retest',async()=>{
 request.mockImplementation(async(url:string)=>url==='/api/v1/repair/missions'?{missions:[{mission_id:'m1',skill_id:'java.loops',title:'Loop repair',description:null,status:'open',estimated_minutes:10}],verified_retest_enabled:false}:{lessons:[]});
 render(<MemoryRouter initialEntries={['/repair/java.loops']}><Routes><Route path="/repair/:skillId" element={<RepairMission/>}/></Routes></MemoryRouter>);
 expect(await screen.findByRole('note')).toHaveTextContent('A repair-specific verified retest is not enabled.');
 expect(screen.getByRole('button',{name:'Start independent follow-up'})).toBeEnabled();
});
it('does not report an empty lesson catalog while it is still loading',async()=>{
 request.mockImplementation((url:string)=>url==='/api/v1/repair/missions'?Promise.resolve({missions:[],verified_retest_enabled:false}):new Promise(()=>{}));
 render(<MemoryRouter initialEntries={['/repair/java.loops']}><Routes><Route path="/repair/:skillId" element={<RepairMission/>}/></Routes></MemoryRouter>);
 expect(await screen.findByText('Loading related lessons.')).toBeInTheDocument();
 expect(screen.queryByText('No lesson is currently available for this skill.')).not.toBeInTheDocument();
});
