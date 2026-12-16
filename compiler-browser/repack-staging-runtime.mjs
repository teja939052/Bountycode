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
const javaEntryPoints=readdirSync(join(root,"ristretto/assets"))
  .filter(name=>/^index-[^/]+\.js$/.test(name))
  .filter(name=>{
    const source=readFileSync(join(root,"ristretto/assets",name),"utf8");
    return source.includes("var n=[")&&source.includes("bountyforge-v1");
  });
if(javaEntryPoints.length!==1)throw Error(`Expected one hashed Java bridge entrypoint, found ${javaEntryPoints.length}`);
const jsFile=join(root,"ristretto/assets",javaEntryPoints[0]);
let source=readFileSync(jsFile,"utf8");
const marker="var n=[";
const start=source.indexOf(marker);
const end=source.indexOf("],r=[]",start);
if(start<0||end<0)throw Error("Java bridge parent allowlist marker not found");
const old=source.slice(start+marker.length,end).match(/`https:\/\/[^`]+`/g)?.map(value=>value.slice(1,-1))??[];
if(!old.length||old.some(value=>!previous.includes(value)))throw Error("Java bridge allowlist contains an unexpected parent origin");
source=source.slice(0,start)+marker+parents.map(value=>"`"+value+"`").join(",")+source.slice(end);
writeFileSync(jsFile,source);

policy.parents=parents;
policy.csp=policy.csp.replace(/frame-ancestors[^;]+;/,`frame-ancestors ${parents.join(" ")};`);
writeFileSync(join(root,"host-policy.json"),JSON.stringify(policy,null,2)+"\n");
let config=readFileSync(join(root,"bountyforge/config.mjs"),"utf8");
config=config.replace(/export const allowedParents = \[[^;]+\];/,`export const allowedParents = ${JSON.stringify(parents)};`);
writeFileSync(join(root,"bountyforge/config.mjs"),config);
let headers=readFileSync(join(root,"_headers"),"utf8");
headers=headers.replace(/frame-ancestors [^;]+;/,`frame-ancestors ${parents.join(" ")};`);
writeFileSync(join(root,"_headers"),headers);

const inventoryPath=join(root,"runtime-inventory.json");
const inventory=json("runtime-inventory.json");
for(const entry of inventory){
  const bytes=readFileSync(join(root,entry.path));
  entry.size=bytes.length;
  entry.sha256=createHash("sha256").update(bytes).digest("hex");
}
writeFileSync(inventoryPath,JSON.stringify(inventory,null,2)+"\n");
console.log(`Repacked staging policy for ${parents.length} exact parent origin(s); ${inventory.length} inventory entries refreshed.`);
