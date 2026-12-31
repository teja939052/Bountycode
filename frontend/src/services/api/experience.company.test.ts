import {afterEach, expect, it, vi} from 'vitest';
const request=vi.hoisted(()=>vi.fn());
vi.mock('./request',()=>({requestWithRetry:request}));
import {experienceApi} from './experience';
const profile={targets:[{company_id:'example',role_id:'Engineer',deadline:null}],options:[{id:'example',name:'Example',roles:[{id:'Engineer',name:'Engineer'}]}]};
const coverage={basis:'configured_pattern_scope_not_verified_employer_requirements',required_skills:10,skills_with_released_supply:6,skills_without_released_supply:4,independently_observed_skills:3,unassessed_skills:7,demonstrated_skills:2,mastered_skills:1,demonstrated_coverage:.2};
afterEach(()=>request.mockReset());
it('loads the selected role lens and preserves the backend counts and destination',async()=>{
 request.mockImplementation(async(url:string)=>url.includes('/preferences')?profile:{readiness:{status:'blueprint_unverified',score:null,coverage},note:'Shared evidence',activities:[{id:'a',title:'Lesson',domain:'java',kind:'lesson',minutes:10,difficulty:'mixed',launchable:true,destination:'/lessons/a',reason:'Shared skill'}]});
 const result=await experienceApi.load({area:'companies'});
 expect(result).toMatchObject({kind:'companies',targets:[{readiness:{coverage},activities:[{destination:'/lessons/a',launchable:true}]}]});
 expect(request.mock.calls[1][0]).toBe('/api/v1/company-prep/lens/example?role=Engineer&limit=24');
});
it('reports a lens failure without inventing an empty catalog',async()=>{
 request.mockImplementation(async(url:string)=>{if(url.includes('/preferences'))return profile;throw new Error('offline')});
 expect(await experienceApi.load({area:'companies'})).toMatchObject({targets:[{unavailable:true,activities:[]}]});
});
it('propagates an expired session instead of hiding it as a lens outage',async()=>{
 request.mockImplementation(async(url:string)=>{if(url.includes('/preferences'))return profile;throw Object.assign(new Error('Unauthorized'),{status:401})});
 await expect(experienceApi.load({area:'companies'})).rejects.toMatchObject({status:401});
});
