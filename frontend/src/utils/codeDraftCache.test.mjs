import test from "node:test";
import assert from "node:assert/strict";
import {createCodeCache} from "./codeDraftCache.mjs";
const store=()=>{const m=new Map();return {getItem:k=>m.get(k)??null,setItem:(k,v)=>m.set(k,v),removeItem:k=>m.delete(k)}};
test("account and problem identities cannot alias",()=>{
 const storage=store(),a=createCodeCache({owner:"a",storage}),b=createCodeCache({owner:"b",storage});
 assert.equal(a.save("p","python","private"),true);
 assert.equal(b.load("p","python"),null);
 assert.equal(a.load("p","python"),"private");
 assert.equal(a.load("p","java"),null);
 assert.notEqual(a.getKey("x_y","z"),a.getKey("x","y_z"));
 storage.setItem("pp_code_p_python",JSON.stringify({code:"legacy",ts:Date.now()}));
 assert.equal(b.load("p","python"),null);
});
test("guest cache is instance local and ignores persistent store",()=>{
 const storage=store(),a=createCodeCache({storage}),b=createCodeCache({storage});
 a.save(undefined,"python","guest draft");
 assert.equal(b.load(undefined,"python"),null);
 assert.equal(storage.getItem(a.getKey(undefined,"python")),null);
});
test("a delayed save cannot write after an account switch",()=>{
 let owner="a";const storage=store(),cache=createCodeCache({owner,storage,currentOwner:()=>owner});
 cache.save("p","c","old");owner="b";
 assert.equal(cache.save("p","c","late"),false);assert.equal(cache.load("p","c"),null);
 owner="a";assert.equal(cache.load("p","c"),"old");
});
test("expiry, future timestamps, quota errors and oversized drafts fail safely",()=>{
 let now=10;const storage=store(),cache=createCodeCache({owner:"a",storage,now:()=>now});
 assert.equal(cache.save("p","c","x"),true);now=9;assert.equal(cache.load("p","c"),null);
 now=10+7*86400000;assert.equal(cache.load("p","c"),null);
 assert.equal(cache.save("p","c","x".repeat(262145)),false);
 const broken=createCodeCache({owner:"a",storage:{getItem(){throw Error("blocked")},setItem(){throw Error("quota")},removeItem(){throw Error("blocked")}}});
 assert.equal(broken.save("p","c","x"),false);assert.equal(broken.load("p","c"),null);broken.remove("p","c");
});
test("account-owned drafts hydrate from IndexedDB without crossing identities",async()=>{
 const rows=new Map(),idb={get:async key=>rows.get(key)||null,put:async row=>rows.set(row.key,row),remove:async key=>rows.delete(key)};
 const a=createCodeCache({owner:"a",idb});
 const key=a.getKey("p","python");rows.set(key,{key,owner:"a",code:"from idb",ts:Date.now()});
 assert.equal(await a.hydrate("p","python"),"from idb");
 const b=createCodeCache({owner:"b",idb});assert.equal(await b.hydrate("p","python"),null);
});
test("saving a draft writes the account-scoped IndexedDB record",async()=>{
 const rows=new Map(),idb={get:async key=>rows.get(key)||null,put:async row=>rows.set(row.key,row),remove:async key=>rows.delete(key)};
 const cache=createCodeCache({owner:"student",idb});assert.equal(cache.save("p","java","draft"),true);
 await new Promise(resolve=>setTimeout(resolve,0));
 assert.equal(rows.get(cache.getKey("p","java"))?.owner,"student");
 assert.equal(rows.get(cache.getKey("p","java"))?.code,"draft");
});
