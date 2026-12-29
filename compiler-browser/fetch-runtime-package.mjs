import {createHash} from "node:crypto";
import {mkdirSync,readFileSync,writeFileSync,existsSync,mkdtempSync,renameSync,rmSync} from "node:fs";
import {dirname,join,resolve} from "node:path";
import {pathToFileURL} from "node:url";

const hash=bytes=>createHash("sha256").update(bytes).digest("hex");
const MAX_ASSET=25*1024*1024;
const MAX_INVENTORY=4*1024*1024;
const hex=/^[a-f0-9]{64}$/;

function validPath(path){
  return typeof path==="string" && path.length>0 && !path.includes("\\") &&
    !path.split("/").some(s=>!s||s==="."||s===".."||/[<>:"|?*\x00-\x1f]/.test(s)||
      /[. ]$/.test(s)||/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(s));
}

export async function restoreRuntime(workerArg,version,outputArg,fetchImpl=fetch){
  if(!workerArg||!version||!outputArg)throw Error("Usage: node compiler-browser/fetch-runtime-package.mjs WORKER_ORIGIN INVENTORY_VERSION OUTPUT_DIR");
  const worker=new URL(workerArg);
  if(worker.protocol!=="https:"||worker.pathname!=="/"||worker.search||worker.hash||worker.username||worker.password)
    throw Error("Worker origin must be an exact HTTPS origin with no path");
  if(!hex.test(version))throw Error("Inventory version must be a SHA-256 hex string");
  const out=resolve(outputArg);
  if(existsSync(out))throw Error(`Output already exists: ${out}`);
  const origin=worker.origin;
  const fetchAsset=async(path,limit)=>{
    const url=`${origin}/versions/${version}/${path.split("/").map(encodeURIComponent).join("/")}`;
    const response=await fetchImpl(url,{redirect:"error",signal:AbortSignal.timeout(120000)});
    if(!response.ok)throw Error(`Failed to fetch ${path}: ${response.status}`);
    const declared=response.headers.get("content-length");
    if(declared!==null && Number(declared)>limit)throw Error(`Oversized response for ${path}`);
    if(!response.body)throw Error(`Empty response for ${path}`);
    const reader=response.body.getReader();
    const chunks=[];
    let total=0;
    try{
      while(true){
        const {done,value}=await reader.read();
        if(done)break;
        total+=value.byteLength;
        if(total>limit)throw Error(`Oversized response for ${path}`);
        chunks.push(Buffer.from(value));
      }
    }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
    return Buffer.concat(chunks,total);
  };
  const inventoryBytes=await fetchAsset("runtime-inventory.json",MAX_INVENTORY);
  if(hash(inventoryBytes)!==version)throw Error("Inventory SHA-256 does not match requested version");
  const inventory=JSON.parse(inventoryBytes.toString("utf8"));
  if(!Array.isArray(inventory)||inventory.length===0)throw Error("Runtime inventory is empty or invalid");
  const seen=new Set(["runtime-inventory.json"]);
  for(const e of inventory){
    if(!validPath(e?.path)||!Number.isSafeInteger(e.size)||e.size<0||e.size>MAX_ASSET||
        typeof e.sha256!=="string"||!hex.test(e.sha256))throw Error("Invalid inventory entry");
    const folded=e.path.toLowerCase();
    if(seen.has(folded))throw Error(`Duplicate or colliding inventory path: ${e.path}`);
    seen.add(folded);
  }
  for(const path of seen){
    const parts=path.split("/");
    while(parts.length>1){parts.pop();if(seen.has(parts.join("/")))throw Error(`File/directory collision: ${path}`);}
  }
  mkdirSync(dirname(out),{recursive:true});
  const stage=mkdtempSync(join(dirname(out),".bountyforge-restore-"));
  try{
    writeFileSync(join(stage,"runtime-inventory.json"),inventoryBytes,{flag:"wx"});
    for(const entry of inventory){
      const bytes=await fetchAsset(entry.path,entry.size);
      if(bytes.length!==entry.size||hash(bytes)!==entry.sha256)throw Error(`Integrity mismatch for ${entry.path}`);
      const target=join(stage,entry.path);
      mkdirSync(dirname(target),{recursive:true});
      writeFileSync(target,bytes,{flag:"wx"});
    }
    // Re-read the local inventory before making the completed directory visible.
    if(hash(readFileSync(join(stage,"runtime-inventory.json")))!==version)throw Error("Local inventory changed");
    if(existsSync(out))throw Error(`Output already exists: ${out}`);
    renameSync(stage,out);
  }catch(error){rmSync(stage,{recursive:true,force:true});throw error;}
  return inventory.length;
}

if(process.argv[1]&&import.meta.url===pathToFileURL(resolve(process.argv[1])).href){
  const [origin,version,out]=process.argv.slice(2);
  const count=await restoreRuntime(origin,version,out);
  console.log(`Fetched and verified ${count} runtime assets into ${resolve(out)}`);
}
