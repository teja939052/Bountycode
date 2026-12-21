import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {stripTypeScriptTypes} from "node:module";
import {runInNewContext} from "node:vm";

const source = stripTypeScriptTypes(readFileSync(new URL("./single-use-worker.ts", import.meta.url), "utf8")
  .replace('import { createEngine } from "./engine";', ""));
function harness(prepare = false) {
  const messages = [], runs = [], assets = [];
  const self = {postMessage: message => messages.push(message)};
  const pending = Promise.withResolvers();
  runInNewContext(prepare ? source.replace("const prepareJvm = false;", "const prepareJvm = true;") : source, {self, createEngine: (bytes, emit) => {
    assets.push(bytes);
    return pending.promise.then(execute => ({execute:request => execute(request,emit)}));
  }});
  return {
    send: data => self.onmessage({data}), messages, runs, assets,
    ready: (execute = request => runs.push(request)) => pending.resolve(execute),
    fail: () => pending.reject(new Error("load failed")),
  };
}
const request = {id:1, action:"run", stdin:"42"};
test("JVM preparation carries no user data and cannot report student success", async () => {
  const h = harness(true);
  const calls = [];
  let complete;
  const init = new Promise(resolve => {complete = resolve;});
  h.ready(async (req,emit) => {
    calls.push(req);
    if (req.action === "prepare") await init;
    emit({id:req.id,type:"done",exitCode:0});
    return true;
  });
  const prep = h.send({prepare:true,assets:[]});
  const run = h.send({request});
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(calls.length,1);
  assert.equal(calls[0].action,"prepare");
  assert.equal(calls[0].stdin,"");
  assert.equal(calls[0].source,"");
  assert.equal(calls[0].classBytes,undefined);
  assert.deepEqual(h.messages,[]);
  complete();
  await Promise.all([prep,run]);
  assert.equal(calls[1],request);
  assert.deepEqual(h.messages,[{id:1,type:"done",exitCode:0}]);
});
test("failed internal JVM preparation never runs the waiting program", async () => {
  const h = harness(true);
  h.ready((req,emit) => {
    assert.equal(req.action,"prepare");
    emit({id:0,type:"error"});
    return true;
  });
  await Promise.all([h.send({prepare:true,assets:[]}),h.send({request})]);
  assert.ok(h.messages.some(m=>m.id===1 && m.type==="error" && m.fatal));
  assert.ok(!h.messages.some(m=>m.type==="done" || m.type==="executor-ready"));
});
test("preparation alone cannot execute code, and a prepared worker accepts one request only", async () => {
  const h = harness();
  h.ready();
  await h.send({prepare:true, assets:[]});
  assert.equal(h.messages[0].type,"executor-ready");
  assert.equal(h.runs.length,0);
  await h.send({request});
  await h.send({request:{...request,id:2}});
  assert.deepEqual(h.runs,[request]);
  assert.equal(h.messages.at(-1).fatal,true);
});
test("early Run joins in-flight initialization exactly once", async () => {
  const h = harness();
  const prep = h.send({prepare:true,assets:[]});
  const run = h.send({request});
  h.ready();
  await Promise.all([prep,run]);
  assert.equal(h.assets.length,1);
  assert.deepEqual(h.runs,[request]);
  assert.deepEqual(h.messages,[]);
});
test("failed preparation reports the waiting request ID", async () => {
  const h = harness();
  const prep = h.send({prepare:true,assets:[]});
  const run = h.send({request});
  h.fail();
  await Promise.all([prep,run]);
  assert.ok(h.messages.some(m => m.id === 1 && m.fatal));
  assert.deepEqual(h.runs,[]);
});
