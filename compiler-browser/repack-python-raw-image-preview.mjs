// Local experiment only: avoid gzip CPU at the cost of a larger transfer.
// Raw image remains immutable and must pass the exact pristine SHA-256.
import {readFileSync,writeFileSync,cpSync,existsSync,unlinkSync} from "node:fs";
import {gunzipSync} from "node:zlib";
import {resolve,join} from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";
const [parent,out]=process.argv.slice(2).map(x=>resolve(x));assert(parent&&out&&!existsSync(out)&&!out.startsWith(parent+"/"));
const hash=b=>createHash("sha256").update(b).digest("hex");
const input=readFileSync(join(parent,"runtime-inventory.json"));
assert(["93f36ce66bf5f0784b51c6d61fbdc92b8c3357d8b590e1a4045415001a905982","a16da637984b750df3534cba418afaa85120fb5cc2bcc035740f660da31b049d"].includes(hash(input)));
let entries=JSON.parse(input);
for(const e of entries){const b=readFileSync(join(parent,e.path));assert.equal(b.length,e.size);assert.equal(hash(b),e.sha256);}
const gzip="bountyforge/python-bootstrap.9021b9b4da29fb7f.gzip-bin",raw=gunzipSync(readFileSync(join(parent,gzip)),{maxOutputLength:32*1024*1024});
assert.equal(hash(raw),"c8c2794a79daf2f030fac744f72c1f2edfb52b940052bd10c8cba7b937efd5f8");
cpSync(parent,out,{recursive:true,errorOnExist:true,force:false});
const image="bountyforge/python-bootstrap.c8c2794a79daf2f0.raw-bin";
function put(path,bytes){writeFileSync(join(out,path),bytes);const b=Buffer.from(bytes),e={path,size:b.length,sha256:hash(b)};const old=entries.find(x=>x.path===path);if(old)Object.assign(old,e);else entries.push(e);}
unlinkSync(join(out,gzip));entries=entries.filter(e=>e.path!==gzip);put(image,raw);
const worker="bountyforge/worker.mjs";
const source=readFileSync(join(parent,worker),"utf8");
assert.equal(source.split("./python-bootstrap.9021b9b4da29fb7f.gzip-bin").length,2);
put(worker,source.replace("./python-bootstrap.9021b9b4da29fb7f.gzip-bin","./python-bootstrap.c8c2794a79daf2f0.raw-bin"));
put("bountyforge/python-bootstrap-image.mjs",`export async function loadVerifiedBootstrap(descriptor,fetchAsset=fetch){
  if(descriptor.rawBytes!==20971664||descriptor.rawSha256!=="c8c2794a79daf2f030fac744f72c1f2edfb52b940052bd10c8cba7b937efd5f8")throw Error("Unknown raw bootstrap");
  const response=await fetchAsset(descriptor.url);
  if(!response.ok||!response.body)throw Error("Bootstrap unavailable");
  const bytes=new Uint8Array(descriptor.rawBytes),reader=response.body.getReader();let offset=0;
  try{while(true){const {done,value}=await reader.read();if(done)break;if(offset+value.length>bytes.length)throw Error("Bootstrap too large");bytes.set(value,offset);offset+=value.length;}}
  finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
  if(offset!==bytes.length||Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),b=>b.toString(16).padStart(2,"0")).join("")!==descriptor.rawSha256)throw Error("Bootstrap integrity mismatch");
  return bytes;
}`);
entries.sort((a,b)=>a.path.localeCompare(b.path));const manifest=JSON.stringify(entries,null,2)+"\n";writeFileSync(join(out,"runtime-inventory.json"),manifest);console.log(hash(manifest));
