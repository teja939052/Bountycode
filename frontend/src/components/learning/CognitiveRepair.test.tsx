import {afterEach,expect,it,vi} from 'vitest';
import {cleanup,fireEvent,render,screen} from '@testing-library/react';
const request=vi.hoisted(()=>vi.fn());
vi.mock('../../services/api/request',()=>({requestWithRetry:request}));
import CognitiveRepair from './CognitiveRepair';

afterEach(()=>{cleanup();request.mockReset()});

it('announces the server-selected diagnostic as the current guided repair step',async()=>{
 request.mockResolvedValue({
  mission_id:'mission-1',skill_id:'java.loops',stage:'diagnostic',verified:false,history_count:0,
  question:{id:'question-1',version:'v1',encounter_id:'encounter-1',prompt:'Which loop visits each item?',options:[{id:'a',text:'A counted loop'},{id:'b',text:'No loop'}]},
 });
 render(<CognitiveRepair missionId="mission-1"/>);
 fireEvent.click(screen.getByRole('button',{name:'Start guided repair'}));
 expect(await screen.findByText('Which loop visits each item?')).toBeVisible();
 const steps=screen.getByRole('list',{name:'Guided repair stages'});
 expect(steps.querySelectorAll('li')).toHaveLength(3);
 expect(steps.querySelector('[aria-current="step"]')).toHaveTextContent('1. Discover');
 expect(request).toHaveBeenCalledWith('/api/v1/repair/missions/mission-1/cognitive/advance',{method:'POST'},0);
});
