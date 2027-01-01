import {afterEach, expect, it, vi} from 'vitest';
import {cleanup, render, screen} from '@testing-library/react';
import {MemoryRouter} from 'react-router-dom';
import {PreparationWorkspace, formatReviewDueDate, missionDestination, type DailyPlan} from './PreparationWorkspace';
afterEach(cleanup);
it('shows a reserved check and blocked overdue retrieval even on a rest day', () => {
 const plan:DailyPlan={date:'2026-12-31',revision:4,budget_minutes:0,accounted_minutes:0,scheduled_minutes:0,unallocated_minutes:0,over_budget_minutes:0,next_action_id:null,missions:[],targets:[],resume:{session_id:'session/1',skill_id:'java.loops',version:'1',kind:'independent_assessment'},review_obligations:[{skill_id:'java.loops',due_at:'2026-12-30T12:00:00Z',status:'retrieval_unavailable',overdue:true}]};
 render(<MemoryRouter><PreparationWorkspace plan={plan} onBudget={vi.fn()} onLaunch={vi.fn()}/></MemoryRouter>);
 expect(screen.getByRole('link',{name:'Resume check'})).toHaveAttribute('href','/prepare/assessment/java.loops?session=session%2F1');
 expect(screen.getByText(/Overdue.*Independent retrieval is not currently available/)).toBeInTheDocument();
 expect(screen.getByText(/does not by itself complete a review/)).toBeInTheDocument();
});
it('preserves the reserved session for a scheduled assessment',()=>{
 expect(missionDestination({id:'resume:abc',session_id:'abc',skill_id:'java.loops',content_id:'java.loops',version:'1',kind:'assessment',title:'Check',domain:'java',estimated_minutes:5,status:'planned',reason:[]})).toBe('/prepare/assessment/java.loops?session=abc');
});
it('renders server-scheduled retrieval times as readable dates while preserving the machine timestamp',()=>{
 const dueAt='2027-01-15T09:30:00Z';
 const plan:DailyPlan={date:'2027-01-15',revision:5,budget_minutes:20,accounted_minutes:0,scheduled_minutes:0,unallocated_minutes:20,over_budget_minutes:0,next_action_id:null,missions:[],targets:[],review_obligations:[{skill_id:'java.loops',due_at:dueAt,status:'retrieval_available',overdue:false}]};
 render(<MemoryRouter><PreparationWorkspace plan={plan} onBudget={vi.fn()} onLaunch={vi.fn()}/></MemoryRouter>);
 const due=screen.getByText(formatReviewDueDate(dueAt));
 expect(due.tagName).toBe('TIME');
 expect(due).toHaveAttribute('datetime',dueAt);
 expect(due.textContent).not.toContain('T');
});
it('keeps malformed due timestamps visible instead of hiding a server obligation',()=>{
 expect(formatReviewDueDate('unavailable')).toBe('unavailable');
});
