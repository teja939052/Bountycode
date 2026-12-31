import {afterEach,expect,it,vi} from 'vitest';
import {cleanup,render,screen} from '@testing-library/react';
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
