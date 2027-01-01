import {afterEach,expect,it,vi} from 'vitest';
import {cleanup,render,screen,waitFor} from '@testing-library/react';
import {MemoryRouter} from 'react-router-dom';
import PracticeLibrary from './PracticeLibrary';

const {requestWithRetry}=vi.hoisted(()=>({requestWithRetry:vi.fn()}));
vi.mock('../../../services/api/request',()=>({requestWithRetry}));

afterEach(()=>{cleanup();vi.clearAllMocks()});

it('labels the public catalog total as matching formative released supply',async()=>{
  requestWithRetry.mockImplementation((path:string)=>path.startsWith('/api/v1/questions/filters')
    ? Promise.resolve({topics:[],difficulties:[],types:[]})
    : Promise.resolve({questions:[],page:1,pages:1,total:0}));
  render(<MemoryRouter><PracticeLibrary/></MemoryRouter>);
  await waitFor(()=>expect(screen.getByRole('heading',{name:'0 matching released formative questions'})).toBeTruthy());
  expect(screen.queryByText(/15,500/)).toBeNull();
});