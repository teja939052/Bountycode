import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { stripTypeScriptTypes } from "node:module";
import { test } from "node:test";
import { runInNewContext } from "node:vm";

const source = readFileSync(new URL("./split-main.ts",import.meta.url),"utf8");
const code = stripTypeScriptTypes(
  source.slice(source.indexOf("type Spare ="),source.indexOf("let compilingModules")) +
  source.slice(source.indexOf("function prepareExecutor("),source.indexOf("function post("))
).replace("const parallelBoot = false","const parallelBoot = true");

function harness(deviceMemory=8, hardwareConcurrency=8) {
  const workers = [];
  return runInNewContext(code + `
    const retained = {}, imageOwner = retained, immutableModules = new Map();
    let moduleImage;
    ({prepare:()=>prepareExecutor("worker",[]), take:takeExecutor, cleanup:discardSpares,
      image:()=>{ moduleImage = new Uint8Array([12]); }, workers, document})
  `, {
    document:{hidden:false},navigator:{deviceMemory, hardwareConcurrency},
    staticCompilerPath:"compiler",persistentAssetWorker:false,workers,
    startWorker:()=>{
      const worker = {
        terminate(){this.dead=true;},
        postMessage(m){this.data=structuredClone(m);}
      };
      workers.push(worker);
      return worker;
    }
  });
}
test("exclusive one-shot claims prefer ready workers and never share JDK buffers",()=>{
  const h=harness();
  h.prepare();
  assert.equal(h.workers.length,1);
  h.image();
  h.prepare();
  h.prepare();
  assert.equal(h.workers.length,3);
  const [a,b,c]=h.workers;
  assert.deepEqual(Object.keys(b.data).sort(),["assets","modules","prepare"]);
  b.data.assets[0][1][0]=0;
  assert.equal(c.data.assets[0][1][0],12);
  c.onmessage({data:{type:"executor-ready"}});
  assert.equal(h.take().worker,c);
  b.onerror();
  assert.equal(b.dead,true);
  h.cleanup();
  assert.equal(a.dead,true);
  assert.equal(c.dead,undefined);
  assert.equal(h.take(),undefined);
});
test("no parallel boot with limited CPU or memory and no hidden preparation",()=>{
  for(const [memory,threads,count] of [[2,8,0],[4,8,1],[8,4,1],[8,8,3]]){
    const h=harness(memory,threads);
    h.image();
    h.document.hidden=true;
    h.prepare();
    assert.equal(h.workers.length,0);
    h.document.hidden=false;
    h.prepare();
    assert.equal(h.workers.length,count);
  }
});
