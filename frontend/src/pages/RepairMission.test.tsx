import {afterEach,expect,it,vi} from 'vitest';
import {cleanup,render,screen} from '@testing-library/react';
import {MemoryRouter,Route,Routes} from 'react-router-dom';
const request=vi.hoisted(()=>vi.fn());
vi.mock('../services/api/request',()=>({requestWithRetry:request}));
vi.mock('../components/learning/CognitiveRepair',()=>({default:()=> <p>Guided repair available</p>}));
import RepairMission from './RepairMission';
afterEach(()=>{cleanup();request.mockReset()});
it('keeps the recorded repair accessible when the lesson catalog is unavailable',async()=>{
 request.mockImplementation(async(url:string)=>{if(url==='/api/v1/repair/missions')return {missions:[{mission_id:'m1',skill_id:'java.loops',title:'Loop repair',description:null,status:'open',estimated_minutes:10}],verified_retest_enabled:false};throw new Error('offline')});
 render(<MemoryRouter initialEntries={['/repair/java.loops']}><Routes><Route path="/repair/:skillId" element={<RepairMission/>}/></Routes></MemoryRouter>);
 expect(await screen.findByText('Loop repair')).toBeInTheDocument();
 expect(await screen.findByRole('alert')).toHaveTextContent('Lessons could not be loaded');
 expect(screen.getByText('Guided repair available')).toBeInTheDocument();
 expect(screen.queryByText('No lesson is currently available for this skill.')).not.toBeInTheDocument();
});
it('does not report an empty lesson catalog while it is still loading',async()=>{
 request.mockImplementation((url:string)=>url==='/api/v1/repair/missions'?Promise.resolve({missions:[],verified_retest_enabled:false}):new Promise(()=>{}));
 render(<MemoryRouter initialEntries={['/repair/java.loops']}><Routes><Route path="/repair/:skillId" element={<RepairMission/>}/></Routes></MemoryRouter>);
 expect(await screen.findByText('Loading related lessons.')).toBeInTheDocument();
 expect(screen.queryByText('No lesson is currently available for this skill.')).not.toBeInTheDocument();
});
