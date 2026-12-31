import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,readFileSync,rmSync,writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {execFileSync} from "node:child_process";
import {createHash} from "node:crypto";
import {gzipSync,brotliDecompressSync} from "node:zlib";
const script=new URL("./sysroot-compression-report.mjs",import.meta.url).pathname;
test("compares codecs, verifies the source and preserves exact output bytes",()=>{
 const dir=mkdtempSync(join(tmpdir(),"bc-compression-"));
 try {
  const raw=Buffer.from("header file contents\n".repeat(1000));
  const hash=createHash("sha256").update(raw).digest("hex"),input=join(dir,"input.gz"),output=join(dir,"candidate.br");
  writeFileSync(input,gzipSync(raw));
  const json=JSON.parse(execFileSync(process.execPath,[script,input,hash,output],{encoding:"utf8"}));
  assert.equal(json.rawSha256,hash);assert.equal(json.measurements.length,4);
  assert.deepEqual(brotliDecompressSync(readFileSync(output)),raw);
  assert.throws(()=>execFileSync(process.execPath,[script,input,"0".repeat(64)],{stdio:"pipe"}));
  assert.throws(()=>execFileSync(process.execPath,[script,input,hash,output],{stdio:"pipe"}));
 } finally {rmSync(dir,{recursive:true,force:true});}
});
