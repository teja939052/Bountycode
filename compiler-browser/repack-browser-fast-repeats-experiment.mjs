// Local experimental browser-only performance variants. Neither is a release.
import {cpSync,readFileSync,writeFileSync,existsSync} from 'node:fs';
import {join,resolve} from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {patchBrowserCc} from './browsercc-patch.mjs';
const [parentArg,outArg,mode]=process.argv.slice(2);
assert(parentArg&&outArg&&['cpp-pch','java-refill'].includes(mode));
const parent=resolve(parentArg),out=resolve(outArg),hash=x=>createHash('sha256').update(x).digest('hex');
assert(!existsSync(out)&&!out.startsWith(parent+'/'));
const inventory=readFileSync(join(parent,'runtime-inventory.json'));
assert.equal(hash(inventory),'53136c1d5f9a83be544e61c09a7e2d829af5933a3d1da8ecbd08763316132ba3');
const entries=JSON.parse(inventory);
for(const e of entries){const b=readFileSync(join(parent,e.path));assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);}
cpSync(parent,out,{recursive:true,errorOnExist:true,force:false});
const path=mode==='cpp-pch'?'bountyforge/vendor/browsercc/dist/index.js':'ristretto/assets/index-output-recovery.js';
if(mode==='cpp-pch'){
 const manifest=JSON.parse(readFileSync(join(parent,'bountyforge/runtime-chunks.json')));
 const hashes=Object.fromEntries(manifest.assets.filter(a=>/\/(clang|lld)\.wasm$/.test(a.asset)).map(a=>[a.asset.split('/').pop(),a.sha256]));
 patchBrowserCc(join(out,path),{refreshModuleHashes:hashes,enablePch:true,lldLibOnly:true});
}else{
 let source=readFileSync(join(out,path),'utf8');
 const before='if (prepareSingleUse && !parallelBoot && navigator.hardwareConcurrency >= 4';
 const after='if (prepareSingleUse && (!parallelBoot || (moduleImage && imageOwner === retained)) && navigator.hardwareConcurrency >= 4';
 assert.equal(source.split(before).length,2);source=source.replace(before,after);
 writeFileSync(join(out,path),source);
}
const bytes=readFileSync(join(out,path)),entry=entries.find(e=>e.path===path);
Object.assign(entry,{size:bytes.length,sha256:hash(bytes)});
const result=JSON.stringify(entries,null,2)+'\n';writeFileSync(join(out,'runtime-inventory.json'),result);
console.log(JSON.stringify({mode,version:hash(result),changed:[path,'runtime-inventory.json']}));
