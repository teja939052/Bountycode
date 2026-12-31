import {afterEach, describe, expect, it, vi} from 'vitest';

const request = vi.hoisted(() => vi.fn());
vi.mock('./request', () => ({requestWithRetry: request}));
import {experienceApi} from './experience';

const evidence = {skills:[{skill_id:'coding.variables',name:'Variables',domain:'coding',mastery_level:null,distinct_questions:0}]};
const profile = {language:'java',additional_languages:[]};
const lesson = {id:'fixture-lesson',title:'Fixture',skill_id:'coding.variables',language:'java',released:true};

afterEach(() => request.mockReset());

function respond(fail: string[] = []) {
  request.mockImplementation(async (url: string) => {
    const name = url.includes('/study/evidence') ? 'evidence' : url.includes('/study/preferences') ? 'profile' : 'lessons';
    if (fail.includes(name)) throw new Error('Service unavailable');
    return name === 'evidence' ? evidence : name === 'profile' ? profile : {lessons:[lesson]};
  });
}

describe('journey loading', () => {
  it('retains released lessons when evidence is unavailable', async () => {
    respond(['evidence']);
    const result = await experienceApi.load({area:'journey'});
    expect(result).toMatchObject({kind:'journey',unavailable:['evidence'],skills:[],lessons:[{id:'fixture-lesson',destination:'/lessons/fixture-lesson'}]});
  });
  it('retains evidence and marks lesson availability unknown when the catalog fails', async () => {
    respond(['lessons']);
    const result = await experienceApi.load({area:'journey'});
    expect(result).toMatchObject({kind:'journey',unavailable:['lessons'],lessons:[],skills:[{id:'coding.variables'}]});
  });
  it('does not claim the catalog is empty when preferences cannot be loaded', async () => {
    respond(['profile']);
    const result = await experienceApi.load({area:'journey'});
    expect(result).toMatchObject({kind:'journey',unavailable:['lessons'],lessons:[]});
  });
  it('marks both resources unavailable when both fail', async () => {
    respond(['evidence','lessons']);
    const result = await experienceApi.load({area:'journey'});
    expect(result).toMatchObject({kind:'journey',unavailable:['evidence','lessons'],skills:[],lessons:[]});
  });
  it('does not hide an expired or unauthorized session', async () => {
    respond();
    request.mockImplementation(async (url: string) => {
      if (url.includes('/study/evidence')) throw Object.assign(new Error('Unauthorized'), {status:401});
      return url.includes('/study/preferences') ? profile : {lessons:[lesson]};
    });
    await expect(experienceApi.load({area:'journey'})).rejects.toMatchObject({status:401});
  });
});
