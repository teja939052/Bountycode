import {afterEach,expect,it,vi} from 'vitest';
import {cleanup,render,screen} from '@testing-library/react';
import {CompanyReadiness} from './CompanyReadiness';
afterEach(cleanup);
it('renders independent evidence and missing supply using the full scope',()=>{
 render(<CompanyReadiness company="Example" role="Engineer" onPrepare={vi.fn()} readiness={{status:'blueprint_unverified',score:null,coverage:{basis:'pattern',required_skills:10,skills_with_released_supply:6,skills_without_released_supply:4,independently_observed_skills:3,unassessed_skills:7,demonstrated_skills:2,mastered_skills:1,demonstrated_coverage:.2}}}/>);
 expect(screen.getByText('Skills in scope').nextElementSibling).toHaveTextContent('10');
 expect(screen.getByText('Without released supply').nextElementSibling).toHaveTextContent('4');
 expect(screen.getByText(/not employer requirements or a hiring prediction/)).toBeInTheDocument();
});
