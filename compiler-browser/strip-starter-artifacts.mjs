import {readFileSync,writeFileSync,mkdirSync,existsSync} from "node:fs";
import {join} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
import {stripWasmDebug} from "./strip-wasm-debug.mjs";
const [source,out]=process.argv.slice(2);
assert(source&&out&&!existsSync(out));
const hash=b=>createHash("sha256").update(b).digest("hex");
const catalog=JSON.parse(readFileSync(join(source,"catalog.json")));
mkdirSync(out,{recursive:true});
for(const e of catalog){
  const b=readFileSync(join(source,e.file));assert.equal(hash(b),e.sha256);assert.equal(b.length,e.size);
  const trimmed=e.language==="java"?b:stripWasmDebug(b);
  const sha256=hash(trimmed),file=sha256+(e.language==="java"?".json":".wasm");
  writeFileSync(join(out,file),trimmed);
  console.log(JSON.stringify({language:e.language,id:e.id,before:b.length,after:trimmed.length}));
  Object.assign(e,{file,sha256,size:trimmed.length});
}
writeFileSync(join(out,"catalog.json"),JSON.stringify(catalog,null,2)+"\n");
