import {beforeEach,describe,expect,it,vi} from "vitest";
import {requestWithRetry} from "./request";
import {releasedPracticeApi} from "./releasedPractice";
vi.mock("./request",()=>({requestWithRetry:vi.fn()}));
describe("released practice client",()=>{
 beforeEach(()=>vi.clearAllMocks());
 it("starts a server-owned session without a client score",async()=>{
  await releasedPracticeApi.start("q1");
  expect(requestWithRetry).toHaveBeenCalledWith("/api/v1/questions/practice/start",{method:"POST",body:JSON.stringify({question_id:"q1"})},0);
 });
 it("binds answers to version and operation",async()=>{
  await releasedPracticeApi.answer("session","v2","operation","1");
  expect(requestWithRetry).toHaveBeenCalledWith("/api/v1/questions/practice/session/answer",{method:"POST",body:JSON.stringify({operation_id:"operation",option_id:"1",version:"v2"})},0);
 });
 it("loads fresh owned state",async()=>{
  await releasedPracticeApi.view("session");
  expect(requestWithRetry).toHaveBeenCalledWith("/api/v1/questions/practice/session",{cache:"no-store"});
 });
 it("sends a version-bound hint operation",async()=>{
  await releasedPracticeApi.hint("session","v2","hint-op");
  expect(requestWithRetry).toHaveBeenCalledWith("/api/v1/questions/practice/session/hint",{method:"POST",body:JSON.stringify({operation_id:"hint-op",version:"v2"})},0);
 });
});
