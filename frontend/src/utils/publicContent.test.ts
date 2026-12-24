import {describe,it,expect} from "vitest";
import {createContentLoader,publicDestination,validNeutral} from "./publicContent.mjs";
const hash=async text=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(text))),x=>x.toString(16).padStart(2,"0")).join("");
async function fixture(){
 const objects=new Map(),calls=[];
 const payload={kind:"lesson",id:"demo.01",version:"1",mode:"public_formative_read_only",
  title:"Example",skill_id:"dsa.arrays",objective:"Trace an array",theme:"iris",
  scenes:["feel","discover","predict","build","break","transfer","return"].map(phase=>({
   phase,title:phase,narration:"Teaching text",...(phase==="predict"?{prompt:"Choose",options:["A","B"]}:{})
  }))};
 async function put(v){const raw=JSON.stringify(v),key=await hash(raw);objects.set("/content/objects/"+key+".json",raw);return key;}
 const contentHash=await put(payload),shardHash=await put({schema:1,entries:[{id:payload.id,version:payload.version,title:payload.title,skill_id:payload.skill_id,hash:contentHash}]});
 const manifest={schema:1,count:1,shards:{["lesson-"+(await hash(payload.id)).slice(0,2)]:shardHash}};
 objects.set("/content/manifest.json",JSON.stringify(manifest));
 const fetcher=async(url,opts)=>{calls.push({url,opts});const raw=objects.get(url);return new Response(raw??"",{status:raw===undefined?404:200,headers:{"content-type":"application/json"}});};
 return {objects,calls,payload,contentHash,fetcher};
}
describe("public content loader",()=>{
 it("deduplicates simultaneous reads and uses memory without authenticated requests",async()=>{
  const f=await fixture(),loader=createContentLoader({fetcher:f.fetcher,hash});
  const values=await Promise.all([loader.get("lesson","demo.01"),loader.get("lesson","demo.01")]);
  expect(values).toEqual([f.payload,f.payload]);expect(f.calls).toHaveLength(3);
  expect(f.calls.every(c=>c.opts.credentials==="omit")).toBe(true);
  values[0].version="mutated";
  expect(await loader.get("lesson","demo.01")).toEqual(f.payload);
  expect(f.calls).toHaveLength(3);
 });
 it("rejects corrupted objects and traversal IDs",async()=>{
  const f=await fixture();f.objects.set("/content/objects/"+f.contentHash+".json","{}");
  const loader=createContentLoader({fetcher:f.fetcher,hash});
  expect(await loader.get("lesson","demo.01")).toBeNull();
  expect(await loader.get("lesson","../private")).toBeNull();
 });
 it("does not load objects for an empty public manifest",async()=>{
  const f=await fixture();f.objects.set("/content/manifest.json",JSON.stringify({schema:1,count:0,shards:{}}));
  const loader=createContentLoader({fetcher:f.fetcher,hash});
  await loader.prefetch("question","demo.01");
  expect(await loader.get("question","demo.01")).toBeNull();
  expect(f.calls.map(c=>c.url)).toEqual(["/content/manifest.json"]);
 });
 it("does not reopen cached content when manifest refresh fails",async()=>{
  const f=await fixture();let now=0;
  const loader=createContentLoader({fetcher:f.fetcher,hash,now:()=>now});
  expect(await loader.get("lesson","demo.01")).toEqual(f.payload);
  now=60_000;f.objects.delete("/content/manifest.json");
  expect(await loader.get("lesson","demo.01")).toBeNull();
 });
 it("does not use stale content after manifest expiry",async()=>{
  const f=await fixture();let now=0;
  const loader=createContentLoader({fetcher:f.fetcher,hash,now:()=>now});
  expect(await loader.get("lesson","demo.01")).toEqual(f.payload);
  now=61_000;f.objects.set("/content/manifest.json",JSON.stringify({schema:1,count:0,shards:{}}));
  expect(await loader.get("lesson","demo.01")).toBeNull();
 });
});

describe("public content bounds",()=>{
 it("does not return an object whose manifest expires during the fetch",async()=>{
  const f=await fixture();let now=0;
  const loader=createContentLoader({hash,now:()=>now,fetcher:async(url,opts)=>{
   const response=await f.fetcher(url,opts);
   if(url.endsWith(f.contentHash+".json"))now=60_001;
   return response;
  }});
  expect(await loader.get("lesson","demo.01")).toBeNull();
 });
 it("rejects an oversized response even without a content-length header",async()=>{
  const f=await fixture();f.objects.set("/content/objects/"+f.contentHash+".json","x".repeat(262145));
  expect(await createContentLoader({hash,fetcher:f.fetcher}).get("lesson","demo.01")).toBeNull();
 });
 it("uses the network when persistent storage fails",async()=>{
  const f=await fixture();
  const loader=createContentLoader({hash,fetcher:f.fetcher,persistent:{get:async()=>{throw Error("unavailable")},put:async()=>{throw Error("quota")}}});
  expect(await loader.get("lesson","demo.01")).toEqual(f.payload);
 });
});


async function skillFixture(){
 const f=await fixture(),skill="dsa.arrays",entries=Array.from({length:49},(_,i)=>({id:"sample."+i,version:"1",title:"Sample "+i,hash:"a".repeat(64)}));
 async function put(v){const raw=JSON.stringify(v),key=await hash(raw);f.objects.set("/content/objects/"+key+".json",raw);return key;}
 const pages=await Promise.all([entries.slice(0,48),entries.slice(48)].map((rows,i)=>put({schema:1,kind:"question",skill_id:skill,page:i+1,entries:rows})));
 const bucket=await put({schema:1,groups:[{skill_id:skill,count:49,pages}]});
 f.objects.set("/content/manifest.json",JSON.stringify({schema:1,count:49,shards:{},catalog:{["question-"+(await hash(skill)).slice(0,2)]:bucket}}));
 return {...f,skill,entries,pages,bucket};
}
describe("paged public discovery",()=>{
 it("loads only one page and caches the directory and page",async()=>{
  const f=await skillFixture(),loader=createContentLoader({fetcher:f.fetcher,hash});
  const first=await loader.listSkill("question",f.skill,1);
  expect(first?.entries).toEqual(f.entries.slice(0,48));expect(first?.pages).toBe(2);expect(f.calls).toHaveLength(3);
  const second=await loader.listSkill("question",f.skill,2);
  expect(second?.entries).toEqual(f.entries.slice(48));expect(f.calls).toHaveLength(4);
  expect((await loader.listSkill("question",f.skill,3))?.entries).toEqual([]);expect(f.calls).toHaveLength(4);
  expect(f.calls.every(c=>c.opts.credentials==="omit")).toBe(true);
 });
 it("fails closed if page expires in transit or is corrupted",async()=>{
  const f=await skillFixture();let now=0;
  const loader=createContentLoader({hash,now:()=>now,fetcher:async(url,opts)=>{
   const r=await f.fetcher(url,opts);if(url.endsWith(f.pages[0]+".json"))now=60001;return r;
  }});
  expect(await loader.listSkill("question",f.skill)).toBeNull();
  f.objects.set("/content/objects/"+f.pages[0]+".json","{}");
  expect(await createContentLoader({hash,fetcher:f.fetcher}).listSkill("question",f.skill)).toBeNull();
 });
 it("never prefetches assessments, answers, repairs or external URLs",()=>{
  expect(publicDestination("/lessons/dsa.binary_search.01")).toEqual({kind:"lesson",id:"dsa.binary_search.01"});
  expect(publicDestination("/prepare/practice/item%3A1")).toEqual({kind:"question",id:"item:1"});
  for(const path of ["/prepare/assessment/skill","/prepare/reference/item","/repair/skill","https://example.com/lessons/x","/lessons/%2Fprivate","/lessons/x?secret=1","/prepare/practice/%ZZ"])expect(publicDestination(path)).toBeNull();
 });
 it("accepts only a reviewed neutral frame shape, no nested grading keys",()=>{
  const neutral={layout:"array",caption:"Starting values",cells:[{label:"0",value:"4"}]};
  expect(validNeutral(neutral)).toBe(true);
  expect(validNeutral({...neutral,cells:[{...neutral.cells[0],correct_index:1}]})).toBe(false);
  expect(validNeutral({...neutral,cells:[neutral.cells[0],neutral.cells[0]]})).toBe(false);
 });
 it("loads a neutral public question, rejects a private-field-contaminated object and returns an independent copy",async()=>{
  const f=await fixture(),payload={kind:"question",id:"q.01",version:"1",title:"Question",skill_id:"dsa.arrays",mode:"public_formative_read_only",prompt:"Choose",options:["one","two"],difficulty:"easy",neutral:{layout:"array",caption:"Initial",cells:[{label:"0",value:"4"}]}};
  async function put(v){const raw=JSON.stringify(v),key=await hash(raw);f.objects.set("/content/objects/"+key+".json",raw);return key;}
  const key=await put(payload),shard=await put({schema:1,entries:[{id:payload.id,version:"1",title:payload.title,skill_id:payload.skill_id,hash:key}]});
  f.objects.set("/content/manifest.json",JSON.stringify({schema:1,count:1,shards:{["question-"+(await hash(payload.id)).slice(0,2)]:shard}}));
  const loader=createContentLoader({hash,fetcher:f.fetcher});
  const first=await loader.get("question",payload.id);expect(first).toEqual(payload);
  first.neutral.cells[0].value="modified";expect(await loader.get("question",payload.id)).toEqual(payload);
  const contaminated=await put({...payload,correct_index:0}),badShard=await put({schema:1,entries:[{id:payload.id,version:"1",title:payload.title,skill_id:payload.skill_id,hash:contaminated}]});
  f.objects.set("/content/manifest.json",JSON.stringify({schema:1,count:1,shards:{["question-"+(await hash(payload.id)).slice(0,2)]:badShard}}));
  expect(await createContentLoader({hash,fetcher:f.fetcher}).get("question",payload.id)).toBeNull();
 });
});

it("accepts both coding and MCQ sequences while rejecting nested private fields",async()=>{
 const f=await fixture();
 const neutral={layout:"array",caption:"Starting values",cells:[{label:"0",value:"4"}]};
 const second={...neutral,caption:"Second input view",visual:{kind:"coordinates",x:1,y:0,extent:2}};
 const common={kind:"question",id:"q.combined",version:"1",title:"Example",skill_id:"dsa.arrays",mode:"public_formative_read_only",prompt:"Practice",difficulty:"easy",neutral,neutral_sequence:[neutral,second]};
 async function put(v){const raw=JSON.stringify(v),key=await hash(raw);f.objects.set("/content/objects/"+key+".json",raw);return key;}
 async function get(payload,entryPatch={}){
  const key=await put(payload),shard=await put({schema:1,entries:[{id:common.id,version:common.version,title:common.title,skill_id:common.skill_id,hash:key,...entryPatch}]});
  f.objects.set("/content/manifest.json",JSON.stringify({schema:1,count:1,shards:{["question-"+(await hash(common.id)).slice(0,2)]:shard}}));
  return createContentLoader({hash,fetcher:f.fetcher}).get("question",common.id);
 }
 for(const variant of [{...common,format:"code"},{...common,options:["one","two"]}]){
  expect(await get(variant)).toEqual(variant);
  for(const invalid of [{...variant,hidden_tests:[]},{...variant,correct_index:0},{...variant,solution_sequence:[second]},
   {...variant,neutral_sequence:[second]},{...variant,neutral_sequence:Array(17).fill(neutral)},
   {...variant,neutral_sequence:[neutral,{...second,visual:{...second.visual,x:3}}]},
   {...variant,neutral_sequence:[neutral,{...second,cells:[{label:"0",value:"4",answer:1}]}]}]){
   expect(await get(invalid)).toBeNull();
  }
  expect(await get(variant,{skill_id:"other.skill"})).toBeNull();
 }
 expect(await get({...common,format:"code",options:["one","two"]})).toBeNull();
 expect(publicDestination("/solve/q.combined")).toEqual({kind:"question",id:"q.combined"});
});
