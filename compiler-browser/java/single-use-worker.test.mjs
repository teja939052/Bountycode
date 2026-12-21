import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {stripTypeScriptTypes} from "node:module";
import {runInNewContext} from "node:vm";

const source = stripTypeScriptTypes(readFileSync(new URL("./single-use-worker.ts", import.meta.url), "utf8")
  .replace('import { createEngine } from "./engine";', ""));
function harness() {
  const messages = [], runs = [], assets = [];
  const self = {postMessage: message => messages.push(message)};
  const pending = Promise.withResolvers();
  runInNewContext(source, {self, createEngine: bytes => {
    assets.push(bytes);
    return pending.promise;
  }});
  return {
    send: data => self.onmessage({data}), messages, runs, assets,
    ready: () => pending.resolve({execute: request => runs.push(request)}),
    fail: () => pending.reject(new Error("load failed")),
  };
}
const request = {id:1, action:"run", stdin:"42"};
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
