import {createHash} from "node:crypto";
import {mkdirSync,readFileSync,writeFileSync,existsSync} from "node:fs";
import {dirname,join,resolve} from "node:path";

const [workerArg,version,outputArg]=process.argv.slice(2);
if(!workerArg||!version||!outputArg)throw Error("Usage: node compiler-browser/fetch-runtime-package.mjs WORKER_ORIGIN INVENTORY_VERSION OUTPUT_DIR");
const worker=new URL(workerArg);
if(worker.protocol!=="https:"||worker.pathname!=="/")throw Error("Worker origin must be an exact HTTPS origin with no path");
if(!/^[a-f0-9]{64}$/.test(version))throw Error("Inventory version must be a SHA-256 hex string");
const out=resolve(outputArg);
if(existsSync(out))throw Error(`Output already exists: ${out}`);
const origin=worker.origin;
const fetchAsset=async path=>{
  const response=await fetch(`${origin}/versions/${version}/${path}`);
  if(!response.ok)throw Error(`Failed to fetch ${path}: ${response.status}`);
  return new Uint8Array(await response.arrayBuffer());
};
const inventoryBytes=await fetchAsset("runtime-inventory.json");
const inventory=JSON.parse(Buffer.from(inventoryBytes));
if(!Array.isArray(inventory)||inventory.length===0)throw Error("Runtime inventory is empty or invalid");
mkdirSync(out,{recursive:true});
writeFileSync(join(out,"runtime-inventory.json"),inventoryBytes,{flag:"wx"});
const hash=bytes=>createHash("sha256").update(bytes).digest("hex");
for(const entry of inventory){
  if(typeof entry?.path!=="string"||!Number.isSafeInteger(entry.size)||typeof entry.sha256!=="string")throw Error("Invalid inventory entry");
  const bytes=await fetchAsset(entry.path);
  if(bytes.length!==entry.size||hash(bytes)!==entry.sha256)throw Error(`Integrity mismatch for ${entry.path}`);
  const target=join(out,entry.path);
  mkdirSync(dirname(target),{recursive:true});
  writeFileSync(target,bytes,{flag:"wx"});
}
console.log(`Fetched and verified ${inventory.length} runtime assets into ${out}`);
