import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { stripTypeScriptTypes } from "node:module";
import { runInNewContext } from "node:vm";
import { join } from "node:path";

const source = readFileSync(new URL("./split-main.ts",import.meta.url),"utf8");
const body = stripTypeScriptTypes(source.slice(source.indexOf("let moduleImage:"),source.indexOf("// Capture only")));
function cache(memory = 8) {
  return runInNewContext(body + `
    let retained = {};
    const cacheJdkImage = true;
    ({load:bytes=>prepareImage([["jdk.zip",bytes]]),read:()=>structuredClone(moduleImage),
      expire:()=>{retained=undefined;}})
  `, { navigator:{deviceMemory:memory}, crypto, structuredClone, Blob, Uint8Array, DecompressionStream });
}
test("unknown JDK bytes fall back without populating the image cache",async()=>{
  const slot=cache();
  await slot.load(new Uint8Array(256));
  assert.equal(slot.read(),undefined);
});
test("verified JDK image survives mutations to a disposable worker copy",{
  skip: !process.env.BOUNTYFORGE_IMAGE_TEST_DIR && "requires the pinned R2 package"
},async()=>{
  const zip = new Uint8Array(readFileSync(join(process.env.BOUNTYFORGE_IMAGE_TEST_DIR,
    "ristretto/runtime/24e4e88c40d8ed42-jdk-21.zip")));
  const slot=cache();
  await slot.load(zip);
  const first=slot.read();
  assert.equal(first.length,48645257);
  first[0]^=255;
  assert.notEqual(slot.read()[0],first[0]);
  const low=cache(2);
  await low.load(zip);
  assert.equal(low.read(),undefined);
  const expired=cache();
  const pending=expired.load(zip);
  expired.expire();
  await pending;
  assert.equal(expired.read(),undefined);
});
