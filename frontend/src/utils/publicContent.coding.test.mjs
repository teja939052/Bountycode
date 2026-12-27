import {test} from "vitest";
import assert from "node:assert/strict";
import {createContentLoader,sha256,validPublicQuestion,publicDestination} from "./publicContent.mjs";

const code=()=>({kind:"question",id:"code.sample",version:"1",title:"Example",
  skill_id:"dsa.arrays",mode:"public_formative_read_only",format:"code",
  prompt:"Example coding statement",difficulty:"easy",
  neutral:{layout:"array",caption:"Initial state",cells:[{label:"0",value:"2"}]}});
const choice=()=>{const {format,...q}=code();return {...q,options:["A","B"]}};

test("coding and legacy choice DTOs have disjoint, strict public shapes",()=>{
  assert.equal(validPublicQuestion(code()),true);
  assert.equal(validPublicQuestion(choice()),true);
  for(const key of ["options","correct_index","solution","starter_code","hidden_test_cases","hints","browser_function"])
    assert.equal(validPublicQuestion({...code(),[key]:[]}),false);
  assert.equal(validPublicQuestion({...choice(),format:"code"}),false);
  assert.equal(validPublicQuestion({...code(),format:"sql"}),false);
  assert.equal(validPublicQuestion({...code(),id:"../secret"}),false);
  assert.equal(validPublicQuestion({...code(),mode:"assessment"}),false);
});

test("hash-addressed coding preview uses only public JSON and never auth credentials",async()=>{
  const objects=new Map(),calls=[],q=code();
  const put=async v=>{const raw=JSON.stringify(v),hash=await sha256(raw);objects.set("/content/objects/"+hash+".json",raw);return hash};
  const key=await put(q),bucket=await put({schema:1,entries:[{id:q.id,version:q.version,title:q.title,skill_id:q.skill_id,hash:key}]});
  objects.set("/content/manifest.json",JSON.stringify({schema:1,count:1,shards:{["question-"+(await sha256(q.id)).slice(0,2)]:bucket}}));
  const loader=createContentLoader({fetcher:async(url,opts)=>{calls.push({url,opts});const raw=objects.get(url);return new Response(raw??"",{status:raw?200:404,headers:{"content-type":"application/json"}})}});
  const [a,b]=await Promise.all([loader.get("question",q.id),loader.get("question",q.id)]);
  assert.deepEqual(a,q);assert.deepEqual(b,q);assert.equal(calls.length,3);
  assert.ok(calls.every(c=>c.opts.credentials==="omit"));
  assert.equal(a.options,undefined);
  a.prompt="mutated";assert.deepEqual(await loader.get("question",q.id),q);
});

test("speculative route parsing allows only plain coding paths",()=>{
  assert.deepEqual(publicDestination("/solve/code.sample"),{kind:"question",id:"code.sample"});
  for(const path of ["/solve/%2Fsecret","/solve/code.sample?private=1","/solve/../secret","/solve/code.sample/solution","/prepare/assessment/code.sample"])
    assert.equal(publicDestination(path),null);
});
