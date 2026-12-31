import {afterEach,expect,it,vi} from 'vitest';
import {cleanup,render,screen} from '@testing-library/react';
import {MemoryRouter} from 'react-router-dom';
const request=vi.hoisted(()=>vi.fn());
vi.mock('../services/api/request',()=>({requestWithRetry:request}));
vi.mock('../store/authStore',()=>({default:(selector:(s:unknown)=>unknown)=>selector({user:{id:'test',name:'Student'},logout:vi.fn()})}));
import DashboardOverview from './DashboardOverview';
afterEach(()=>{cleanup();request.mockReset()});
it('shows the exact reserved check and overdue review on the dashboard',async()=>{
 const plan={date:'2026-12-31',revision:1,budget_minutes:0,accounted_minutes:0,scheduled_minutes:0,unallocated_minutes:0,over_budget_minutes:0,next_action_id:null,missions:[],targets:[],resume:{session_id:'reserved',skill_id:'java.loops',version:'1',kind:'independent_assessment'},review_obligations:[{skill_id:'java.loops',due_at:'2026-12-30',status:'retrieval_unavailable',overdue:true}]};
 request.mockImplementation(async(url:string)=>{if(url==='/api/v1/study/today')return plan;throw new Error('Not loaded')});
 render(<MemoryRouter><DashboardOverview/></MemoryRouter>);
 expect(await screen.findByRole('link',{name:'Resume check'})).toHaveAttribute('href','/prepare/assessment/java.loops?session=reserved');
 expect(screen.getByText(/Overdue.*Independent retrieval is not currently available/)).toBeInTheDocument();
 expect(screen.getByRole('link',{name:'Revision'})).toHaveAttribute('href','/prepare?area=practice&mode=revision');
});
