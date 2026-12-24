import {test} from "node:test";
import assert from "node:assert/strict";
import {onRequest} from "../functions/api/[[path]].js";
const env={API_URL:"https://api.example.test"};
test("missing or unsafe origin fails closed",async()=>{
 for(const value of [undefined,"http://api.example.test","https://api.example.test/path","https://pages.example.test"]){
  const res=await onRequest({request:new Request("https://pages.example.test/api/v1/auth/me"),env:{API_URL:value}});
  assert.equal(res.status,503);
 }
});
test("rejects cross-origin mutations",async()=>{
 const res=await onRequest({request:new Request("https://pages.example.test/api/v1/auth/login",{method:"POST",headers:{Origin:"https://evil.example.test"},body:"{}"}),env});
 assert.equal(res.status,403);
});
test("forwards login body, cookies and status without caching",async(t)=>{
 t.mock.method(globalThis,"fetch",async(url,init)=>{
  assert.equal(url,"https://api.example.test/api/v1/auth/login?q=1");
  assert.equal(init.redirect,"manual");
  assert.equal(init.headers.get("cookie"),"pp_token=old");
  assert.equal(await new Response(init.body).text(),'{"email":"student@example.test"}');
  const h=new Headers();
  h.append("set-cookie","pp_token=first; Path=/; Secure; HttpOnly");
  h.append("set-cookie","pp_refresh_token=second; Path=/; Secure; HttpOnly");
  return new Response('{"ok":true}',{status:201,headers:h});
 });
 const request=new Request("https://pages.example.test/api/v1/auth/login?q=1",{method:"POST",headers:{Origin:"https://pages.example.test",Cookie:"pp_token=old"},body:'{"email":"student@example.test"}'});
 const res=await onRequest({request,env});
 assert.equal(res.status,201);
 assert.equal(res.headers.get("cache-control"),"private, no-store");
 assert.equal(res.headers.getSetCookie().length,2);
 assert.deepEqual(await res.json(),{ok:true});
});
test("network failures return structured 502",async(t)=>{
 t.mock.method(globalThis,"fetch",async()=>{throw Error("unreachable")});
 const res=await onRequest({request:new Request("https://pages.example.test/api/v1/auth/me"),env});
 assert.equal(res.status,502);
});

test("stalled health and profile reads are cancelled before browser retry",async(t)=>{
 t.mock.timers.enable({apis:["setTimeout"]});
 t.mock.method(globalThis,"fetch",async(url,init)=>new Promise((resolve,reject)=>{
  init.signal.addEventListener("abort",()=>reject(init.signal.reason));
 }));
 for(const path of ["auth/supabase/session","health/live"]){
  const pending=onRequest({request:new Request("https://pages.example.test/api/v1/"+path),env});
  t.mock.timers.tick(12000);
  const res=await pending;
  assert.equal(res.status,504);
  assert.equal(res.headers.get("cache-control"),"no-store");
  assert.equal((await res.json()).code,"BACKEND_TIMEOUT");
 }
});

test("Render startup HTML becomes retryable JSON",async(t)=>{
 t.mock.method(globalThis,"fetch",async(url,init)=>{
  assert.equal(init.signal,undefined);
  assert.equal(init.headers.get("accept"),"application/json");
  return new Response("<html>Render starting</html>",{status:200,headers:{"Content-Type":"text/html"}});
 });
 const res=await onRequest({request:new Request("https://pages.example.test/api/v1/auth/supabase/session",{method:"POST",headers:{Authorization:"Bearer test"}}),env});
 assert.equal(res.status,503);
 assert.equal(res.headers.get("retry-after"),"2");
 assert.equal((await res.json()).code,"BACKEND_STARTING");
});
test("auth API suppresses upstream navigation redirects",async(t)=>{
 t.mock.method(globalThis,"fetch",async()=>new Response(null,{status:302,headers:{Location:"https://api.example.test/loading"}}));
 const res=await onRequest({request:new Request("https://pages.example.test/api/v1/auth/me"),env});
 assert.equal(res.status,503);
 assert.equal(res.headers.get("location"),null);
});
