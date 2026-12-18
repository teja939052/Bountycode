import {createHash} from "node:crypto";
import {readFileSync,readdirSync,writeFileSync} from "node:fs";
import {join,resolve} from "node:path";

const [packageArg,...parentArgs]=process.argv.slice(2);
if(!packageArg||parentArgs.length===0)throw Error("Usage: node repack-staging-runtime.mjs PACKAGE_DIR HTTPS_PARENT...");
const root=resolve(packageArg);
const parents=parentArgs.map(value=>{
  const origin=new URL(value).origin;
  if(origin!==value||!origin.startsWith("https://"))throw Error(`Expected exact HTTPS origin: ${value}`);
  return origin;
});
const json=path=>JSON.parse(readFileSync(join(root,path),"utf8"));
const policy=json("host-policy.json");
const previous=policy.parents;
const inventoryPath=join(root,"runtime-inventory.json");
const inventory=json("runtime-inventory.json");
for (const entry of inventory) {
  const bytes=readFileSync(join(root,entry.path));
  if (bytes.length!==entry.size || createHash("sha256").update(bytes).digest("hex")!==entry.sha256) {
    throw Error(`Source runtime integrity mismatch: ${entry.path}`);
  }
}
const html=readFileSync(join(root,"ristretto/bountyforge/index.html"),"utf8");
const activeEntry=html.match(/<script\b[^>]*\bsrc="\/ristretto\/assets\/(index-[^"/]+\.js)"/)?.[1];
const javaEntryPoints=readdirSync(join(root,"ristretto/assets"))
  .filter(name=>/^index-[^/]+\.js$/.test(name))
  .filter(name=>{
    const source=readFileSync(join(root,"ristretto/assets",name),"utf8");
    return source.includes("var n=[")&&source.includes("bountyforge-v1");
  });
if(!activeEntry || !javaEntryPoints.includes(activeEntry)) throw Error("Active Java bridge entrypoint is not recognized");
// A recovery bundle and the original hashed bridge may coexist. Validate every
// recognized bridge before changing any file, including the HTML-selected one.
const replacements=javaEntryPoints.map(name=>{
  const jsFile=join(root,"ristretto/assets",name);
  const source=readFileSync(jsFile,"utf8");
  const marker="var n=[";
  const start=source.indexOf(marker);
  const end=source.indexOf("],r=[]",start);
  if(start<0||end<0) throw Error(`Java bridge parent allowlist marker not found: ${name}`);
  const old=source.slice(start+marker.length,end).match(/`https:\/\/[^`]+`/g)?.map(value=>value.slice(1,-1))??[];
  if(old.length!==previous.length||old.some(value=>!previous.includes(value))||previous.some(value=>!old.includes(value))) throw Error(`Java bridge allowlist does not match source policy: ${name}`);
  return [jsFile,source.slice(0,start)+marker+parents.map(value=>"`"+value+"`").join(",")+source.slice(end)];
});
for(const [file,source] of replacements)writeFileSync(file,source);

policy.parents=parents;
policy.csp=policy.csp.replace(/frame-ancestors[^;]+;/,`frame-ancestors ${parents.join(" ")};`);
writeFileSync(join(root,"host-policy.json"),JSON.stringify(policy,null,2)+"\n");
let config=readFileSync(join(root,"bountyforge/config.mjs"),"utf8");
config=config.replace(/export const allowedParents = \[[^;]+\];/,`export const allowedParents = ${JSON.stringify(parents)};`);
writeFileSync(join(root,"bountyforge/config.mjs"),config);
let headers=readFileSync(join(root,"_headers"),"utf8");
headers=headers.replace(/frame-ancestors [^;]+;/,`frame-ancestors ${parents.join(" ")};`);
writeFileSync(join(root,"_headers"),headers);

for(const entry of inventory){
  const bytes=readFileSync(join(root,entry.path));
  entry.size=bytes.length;
  entry.sha256=createHash("sha256").update(bytes).digest("hex");
}
writeFileSync(inventoryPath,JSON.stringify(inventory,null,2)+"\n");
console.log(`Repacked staging policy for ${parents.length} exact parent origin(s); ${inventory.length} inventory entries refreshed.`);
