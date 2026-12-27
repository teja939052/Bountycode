// Test-only local staging server: never writes or uploads public content.
import {createServer} from "node:http";
import {readFile} from "node:fs/promises";
import {resolve,join} from "node:path";
import assert from "node:assert/strict";
import {createContentLoader} from "../src/utils/publicContent.mjs";
const root=resolve(process.argv[2]);
const server=createServer(async(req,res)=>{
 const name=req.url?.match(/^\/content\/(manifest\.json|topics\.json|objects\/[a-f0-9]{64}\.json)$/)?.[1];
 if(!name||req.headers.authorization||req.headers.cookie){res.writeHead(404).end();return;}
 try{
  const raw=await readFile(join(root,name));
  res.writeHead(200,{"Content-Type":"application/json","Cache-Control":name.startsWith("objects/")?"public, max-age=31536000, immutable":"no-store"});
  res.end(raw);
 }catch{res.writeHead(404).end();}
});
await new Promise((resolve,reject)=>{server.once("error",reject);server.listen(0,"127.0.0.1",resolve);});
try{
 const origin="http://127.0.0.1:"+server.address().port;
 const loader=createContentLoader({fetcher:(path,options)=>fetch(origin+path,options)});
 const [choice,code]=await Promise.all([loader.get("question","fixture"),loader.get("question","fixture.code")]);
 assert.equal(choice?.options?.length,2);
 assert.equal(code?.format,"code");
 assert.equal(code?.options,undefined);
 for(const item of [choice,code]){
  assert.equal(item.neutral_sequence.length,2);
  assert.equal(item.neutral_sequence[1].visual.kind,"coordinates");
  assert.ok(!JSON.stringify(item).includes("Private explanation"));
  for(const key of ["solution","solution_sequence","hints","hidden_tests","correct_index"])assert.ok(!Object.hasOwn(item,key));
 }
 console.log("both preview contracts passed");
}finally{server.closeAllConnections();await new Promise(resolve=>server.close(resolve));}
