import {afterEach,expect,it,vi} from 'vitest';
import {cleanup,fireEvent,render,screen} from '@testing-library/react';
import {MemoryRouter} from 'react-router-dom';
const request=vi.hoisted(()=>vi.fn());
vi.mock('@/services/api/request',()=>({requestWithRetry:request}));
import {PreparationPages} from './PreparationPages';
afterEach(()=>{cleanup();request.mockReset()});
it('paginates released activities within the selected role',async()=>{
 request.mockResolvedValue({page:2,activities:[{id:'two',title:'Second activity',domain:'java',kind:'lesson',minutes:5,difficulty:'mixed',launchable:true,destination:'/lessons/two',reason:'Shared skill'}]});
 const target={id:'example:Engineer',company_id:'example',role_id:'Engineer',company:'Example',role:'Engineer',deadline:null,readiness:{status:'blueprint_unverified' as const,score:null},blueprint_note:'Shared skills',pages:2,total:25,activities:[{id:'one',title:'First activity',domain:'java',kind:'lesson',minutes:5,difficulty:'mixed',launchable:true,destination:'/lessons/one',reason:'Shared skill'}]};
 render(<MemoryRouter><PreparationPages screen={{kind:'companies',targets:[target]}} execute={vi.fn()} busy={false}/></MemoryRouter>);
 fireEvent.click(screen.getByRole('button',{name:'Next'}));
 expect(await screen.findByText('Second activity')).toBeInTheDocument();
 expect(screen.getByText('Page 2 of 2 · 25 activities')).toBeInTheDocument();
 expect(request.mock.calls[0][0]).toBe('/api/v1/company-prep/lens/example?role=Engineer&limit=24&page=2');
 fireEvent.click(screen.getByRole('button',{name:'Previous'}));
 expect(await screen.findByText('First activity')).toBeInTheDocument();
});

it('keeps the previous page visible and retries an unavailable page',async()=>{
 request.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce({page:2,activities:[{id:'two',title:'Recovered activity',domain:'java',kind:'lesson',minutes:5,difficulty:'mixed',launchable:true,destination:'/lessons/two',reason:'Shared skill'}]});
 const target={id:'example:Engineer',company_id:'example',role_id:'Engineer',company:'Example',role:'Engineer',deadline:null,readiness:{status:'blueprint_unverified' as const,score:null},blueprint_note:'Shared skills',pages:2,total:25,activities:[{id:'one',title:'First activity',domain:'java',kind:'lesson',minutes:5,difficulty:'mixed',launchable:true,destination:'/lessons/one',reason:'Shared skill'}]};
 render(<MemoryRouter><PreparationPages screen={{kind:'companies',targets:[target]}} execute={vi.fn()} busy={false}/></MemoryRouter>);
 fireEvent.click(screen.getByRole('button',{name:'Next'}));
 expect(await screen.findByRole('alert')).toHaveTextContent('could not be loaded');
 expect(screen.getByText('First activity')).toBeInTheDocument();
 fireEvent.click(screen.getByRole('button',{name:'Retry'}));
 expect(await screen.findByText('Recovered activity')).toBeInTheDocument();
});
