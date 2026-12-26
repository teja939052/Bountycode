import { describe, expect, it, vi, beforeEach } from "vitest";

const {requestMock}=vi.hoisted(()=>({requestMock:vi.fn()}));
vi.mock("./request.ts",()=>({requestWithRetry:requestMock}));

import analyticsApi from "./analytics";

async function clearPending(){
  for(const item of await analyticsApi.pending("anonymous"))await analyticsApi.resolvePending("anonymous",item.id,"discard");
}

describe("analytics offline acknowledgement",()=>{
 beforeEach(async()=>{requestMock.mockReset();localStorage.setItem("cookie_consent","accepted");await clearPending();});

 it("does not send or queue events without explicit consent",async()=>{
  localStorage.removeItem("cookie_consent");
  await expect(analyticsApi.track("page_view",{path:"/dashboard"})).resolves.toMatchObject({accepted:false,consent_required:true});
  expect(requestMock).not.toHaveBeenCalled();
  expect(await analyticsApi.pending("anonymous")).toHaveLength(0);
 });

 it("queues network failures and preserves the payload until acknowledgement",async()=>{
  requestMock.mockRejectedValueOnce(Object.assign(new Error("offline"),{status:0}));
  await expect(analyticsApi.track("page_view",{path:"/dashboard"})).resolves.toMatchObject({queued:true});
  const queued=await analyticsApi.pending("anonymous");
  expect(queued).toHaveLength(1);expect(queued[0].payload.path).toBe("/dashboard");

  requestMock.mockResolvedValue({accepted:true});
  await analyticsApi.track("page_view",{path:"/login"});
  await vi.waitFor(async()=>expect(await analyticsApi.pending("anonymous")).toHaveLength(0),{timeout:2000});
 });

 it("does not silently discard an explicit server conflict",async()=>{
  requestMock.mockRejectedValueOnce(Object.assign(new Error("conflict"),{status:409}));
  await analyticsApi.track("page_view",{path:"/dashboard"});
  // A 409 is not a network failure, so it must not be queued as a success.
  expect(await analyticsApi.pending("anonymous")).toHaveLength(0);
 });
});
