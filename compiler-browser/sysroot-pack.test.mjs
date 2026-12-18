import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,readFileSync,rmSync,writeFileSync,readdirSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {packSysroot} from "./sysroot-pack.mjs";

test("packs the sysroot into verified content-addressed transfer chunks",()=>{
  const directory=mkdtempSync(join(tmpdir(),"bountyforge-sysroot-test-"));
  try {
    const fixture=Array.from({length:300000},(_,index)=>`path/${index.toString(16).padStart(8,"0")} ${"header-data ".repeat(8)}\n`).join("");
    writeFileSync(join(directory,"sysroot.tar"),Buffer.from(fixture));
    const descriptor=packSysroot(directory,{chunkBytes:256*1024});
    assert.equal(descriptor.file,null);
    assert.ok(Array.isArray(descriptor.chunks)&&descriptor.chunks.length>1);
    assert.equal(descriptor.chunks.reduce((sum,chunk)=>sum+chunk.bytes,0),descriptor.transferBytes);
    assert.equal(readdirSync(directory).filter(name=>name.endsWith(".gzip.bin")).length,descriptor.chunks.length);
    for(const chunk of descriptor.chunks){
      const bytes=readFileSync(join(directory,chunk.file));
      assert.equal(bytes.length,chunk.bytes);
    }
  } finally { rmSync(directory,{recursive:true,force:true}); }
});
