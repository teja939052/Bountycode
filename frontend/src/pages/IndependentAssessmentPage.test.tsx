import {afterEach,expect,it,vi} from 'vitest';
import {cleanup,fireEvent,render,screen} from '@testing-library/react';
import {MemoryRouter,Routes,Route} from 'react-router-dom';
const request=vi.hoisted(()=>vi.fn());
vi.mock('../services/api/request',()=>({requestWithRetry:request}));
vi.mock('../components/learning/NextMission',()=>({default:()=>null}));
import IndependentAssessmentPage from './IndependentAssessmentPage';
afterEach(()=>{cleanup();request.mockReset()});
it('keeps the reservation on conflict and offers the current daily plan',async()=>{
 request.mockRejectedValue(Object.assign(new Error('Reservation unavailable'),{status:409}));
 render(<MemoryRouter initialEntries={['/prepare/assessment/java.loops?session=reserved']}><Routes><Route path="/prepare/assessment/:skillId" element={<IndependentAssessmentPage/>}/></Routes></MemoryRouter>);
 expect(await screen.findByRole('alert')).toHaveTextContent('reservation changed');
 expect(screen.getByRole('link',{name:'Refresh your plan'})).toHaveAttribute('href','/dashboard');
 expect(request).toHaveBeenCalledTimes(1);
 expect(request.mock.calls[0][0]).toBe('/api/v1/questions/assessment/reserved');
});

it('returns to the plan when submitting a stale encounter conflicts',async()=>{
 request.mockResolvedValueOnce({session_id:'reserved',completed:false,question:{id:'q',version:'v1',encounter_id:'enc',prompt:'Choose one',format:'single',options:[{id:'a',text:'Option A'}]}}).mockRejectedValueOnce(Object.assign(new Error('Conflict'),{status:409}));
 render(<MemoryRouter initialEntries={['/prepare/assessment/java.loops?session=reserved']}><Routes><Route path="/prepare/assessment/:skillId" element={<IndependentAssessmentPage/>}/></Routes></MemoryRouter>);
 fireEvent.click(await screen.findByRole('radio',{name:'Option A'}));
 fireEvent.click(screen.getByRole('button',{name:'Submit answer'}));
 expect(await screen.findByRole('alert')).toHaveTextContent('Your answer was not confirmed');
 expect(screen.getByRole('link',{name:'Refresh your plan'})).toHaveAttribute('href','/dashboard');
 expect(request).toHaveBeenCalledTimes(2);
});

it('moves keyboard focus to the server-recorded result after an assessment loads complete',async()=>{
 request.mockResolvedValue({session_id:'reserved',completed:true,result:{status:'accepted',correct:true,feedback:'Recorded by the assessment service.',can_retry:false,mastery_level:'developing',attempt_id:'attempt-1'}});
 render(<MemoryRouter initialEntries={['/prepare/assessment/java.loops?session=reserved']}><Routes><Route path="/prepare/assessment/:skillId" element={<IndependentAssessmentPage/>}/></Routes></MemoryRouter>);
 const result=await screen.findByRole('region',{name:'Correct'});
 expect(result).toHaveFocus();
 expect(result).toHaveAttribute('tabindex','-1');
 expect(request).toHaveBeenCalledWith('/api/v1/questions/assessment/reserved',{cache:'no-store'});
});
