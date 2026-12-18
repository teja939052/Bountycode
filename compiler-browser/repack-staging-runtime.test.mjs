import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {mkdtempSync,mkdirSync,readFileSync,writeFileSync,rmSync} from 'node:fs';
import {join,dirname} from 'node:path';
import {tmpdir} from 'node:os';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const script=fileURLToPath(new URL('./repack-staging-runtime.mjs',import.meta.url));
const previous='https://staging.example.com', next='https://app.example.com';
function fixture(t){
  const root=mkdtempSync(join(tmpdir(),'forge-policy-'));t.after(()=>rmSync(root,{recursive:true,force:true}));
  const policy=`default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; frame-ancestors ${previous}; object-src 'none'`;
  const bridge=`var n=[\`${previous}\`],r=[],i=\`bountyforge-v1\`;`;
  const files={'ristretto/bountyforge/index.html':'<script type="module" src="/ristretto/assets/index-output-recovery.js"></script>',
    'ristretto/assets/index-old.js':bridge,'ristretto/assets/index-output-recovery.js':bridge,
    'bountyforge/config.mjs':`export const allowedParents = ["${previous}"];`,
    'host-policy.json':JSON.stringify({parents:[previous],parentSuffixes:[],csp:policy}), '_headers':`/*\n  Content-Security-Policy: ${policy}\n`};
  const inventory=[];for(const [path,content] of Object.entries(files)){const file=join(root,path);mkdirSync(dirname(file),{recursive:true});writeFileSync(file,content);inventory.push({path,size:Buffer.byteLength(content),sha256:createHash('sha256').update(content).digest('hex')});}
  writeFileSync(join(root,'runtime-inventory.json'),JSON.stringify(inventory));return root;
}
const repack=root=>spawnSync(process.execPath,[script,root,next],{encoding:'utf8'});
test('repack validates and updates original and recovery bridge parent policy',t=>{
 const root=fixture(t);const r=repack(root);assert.equal(r.status,0,r.stderr);for(const name of ['index-old.js','index-output-recovery.js']){const s=readFileSync(join(root,'ristretto/assets',name),'utf8');assert.ok(s.includes(next));assert.ok(!s.includes(previous));}
 const policy=JSON.parse(readFileSync(join(root,'host-policy.json'),'utf8'));assert.deepEqual(policy.parents,[next]);assert.ok(policy.csp.includes(`frame-ancestors ${next};`));assert.ok(policy.csp.includes("script-src 'self' 'wasm-unsafe-eval'"));
 for(const e of JSON.parse(readFileSync(join(root,'runtime-inventory.json'),'utf8'))){const bytes=readFileSync(join(root,e.path));assert.equal(bytes.length,e.size);assert.equal(createHash('sha256').update(bytes).digest('hex'),e.sha256);}
});
test('repack refuses corrupted source asset before modifying policy',t=>{
 const root=fixture(t);writeFileSync(join(root,'ristretto/assets/index-old.js'),'tampered');const r=repack(root);assert.notEqual(r.status,0);assert.match(r.stderr,/Source runtime integrity mismatch/);assert.ok(readFileSync(join(root,'_headers'),'utf8').includes(previous));
});
