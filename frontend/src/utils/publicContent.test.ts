import {describe,it,expect} from "vitest";
import {createContentLoader} from "./publicContent.mjs";
const hash=async text=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(text))),x=>x.toString(16).padStart(2,"0")).join("");
async function fixture(){
 const objects=new Map(),calls=[];
 const payload={kind:"lesson",id:"demo.01",version:"1",mode:"public_formative_read_only",scenes:[]};
 async function put(v){const raw=JSON.stringify(v),key=await hash(raw);objects.set("/content/objects/"+key+".json",raw);return key;}
 const contentHash=await put(payload),shardHash=await put({schema:1,entries:[{id:payload.id,version:payload.version,hash:contentHash}]});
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
