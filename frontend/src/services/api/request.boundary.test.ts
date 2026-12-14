import {afterEach,describe,expect,it,vi} from "vitest";
import {requestWithRetry,setAuthToken} from "./request";
const response=(body:unknown)=>new Response(JSON.stringify(body),{status:200,headers:{"Content-Type":"application/json"}});
afterEach(()=>{vi.unstubAllGlobals();setAuthToken(null)});
describe("request isolation",()=>{
 it("does not reuse another account's cached learner data",async()=>{
  const fetcher=vi.fn().mockResolvedValueOnce(response({owner:"A"})).mockResolvedValueOnce(response({owner:"B"}));
  vi.stubGlobal("fetch",fetcher);
  setAuthToken("a");expect(await requestWithRetry("/api/v1/study/preferences")).toEqual({owner:"A"});
  setAuthToken("b");expect(await requestWithRetry("/api/v1/study/preferences")).toEqual({owner:"B"});
  expect(fetcher).toHaveBeenCalledTimes(2);
  expect(fetcher.mock.calls[1][1].headers.Authorization).toBe("Bearer b");
  expect(fetcher.mock.calls[1][1].cache).toBe("no-store");
 });
 it("does not replay a mutation on server error",async()=>{
  const fetcher=vi.fn().mockResolvedValue(new Response("unavailable",{status:503}));
  vi.stubGlobal("fetch",fetcher);
  await expect(requestWithRetry("/api/v1/study/preferences",{method:"PUT",body:"{}"})).rejects.toThrow();
  expect(fetcher).toHaveBeenCalledTimes(1);
 });
 it("bounds a stalled read and does not retry an expired deadline",async()=>{
  const fetcher=vi.fn((_url:unknown,init:RequestInit)=>new Promise<Response>((_resolve,reject)=>{
   init.signal?.addEventListener("abort",()=>reject(new DOMException("Aborted","AbortError")),{once:true});
  }));
  vi.stubGlobal("fetch",fetcher);
  await expect(requestWithRetry("/api/v1/study/today",{timeoutMs:10})).rejects.toMatchObject({status:408});
  expect(fetcher).toHaveBeenCalledTimes(1);
 });
 it("does not return data after the auth token changes",async()=>{
  let finish!: (r:Response)=>void;
  const fetcher=vi.fn(()=>new Promise<Response>(resolve=>{finish=resolve}));
  vi.stubGlobal("fetch",fetcher);
  setAuthToken("a");
  const pending=requestWithRetry("/api/v1/study/today");
  setAuthToken("b");
  finish(response({owner:"A"}));
  await expect(pending).rejects.toThrow("Session changed");
 });
 it("does not make network requests after abort",async()=>{
  const fetcher=vi.fn();vi.stubGlobal("fetch",fetcher);
  const controller=new AbortController();controller.abort();
  await expect(requestWithRetry("/api/v1/lessons",{signal:controller.signal})).rejects.toMatchObject({name:"AbortError"});
  expect(fetcher).not.toHaveBeenCalled();
 });
});
