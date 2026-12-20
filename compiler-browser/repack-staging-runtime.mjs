import {createHash} from "node:crypto";
import {existsSync,readFileSync,writeFileSync} from "node:fs";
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
const javaHtml=readFileSync(join(root,"ristretto/bountyforge/index.html"),"utf8");
const javaEntryName=javaHtml.match(/\.\.\/assets\/(index-[^"']+\.js)/)?.[1];
if(!javaEntryName)throw Error("Could not determine the Java bridge entrypoint from ristretto/bountyforge/index.html");
if(!/^index-[^/]+\.js$/.test(javaEntryName))throw Error(`Unsafe Java bridge entrypoint: ${javaEntryName}`);
const jsFile=join(root,"ristretto/assets",javaEntryName);
if(!existsSync(jsFile))throw Error(`Missing Java bridge entrypoint: ${javaEntryName}`);
const javaEntrySource=readFileSync(jsFile,"utf8");
if(!javaEntrySource.includes("var n=[")||!javaEntrySource.includes("bountyforge-v1"))throw Error(`Unexpected Java bridge entrypoint: ${javaEntryName}`);
let source=readFileSync(jsFile,"utf8");
const marker="var n=[";
const start=source.indexOf(marker);
const end=source.indexOf("],r=[]",start);
if(start<0||end<0)throw Error("Java bridge parent allowlist marker not found");
const old=source.slice(start+marker.length,end).match(/`https:\/\/[^`]+`/g)?.map(value=>value.slice(1,-1))??[];
if(!old.length||old.some(value=>!previous.includes(value)))throw Error("Java bridge allowlist contains an unexpected parent origin");
source=source.slice(0,start)+marker+parents.map(value=>"`"+value+"`").join(",")+source.slice(end);
writeFileSync(jsFile,source);

// The bridge answers an authenticated hello from its actual parent. An eager
// broadcast to every historical parent produces cross-origin console errors
// and is unnecessary for startup, especially when the package is delivered
// from a versioned R2 prefix.
const readyBroadcast=/for\(let [A-Za-z_$][\\w$]* of [A-Za-z_$][\\w$]*\)[A-Za-z_$][\\w$]*\([A-Za-z_$][\\w$]*,\{type:`ready`,javaSplitWorkers:!0,javaFreshReactor:[A-Za-z_$][\\w$]*,javaSharedModules:[A-Za-z_$][\\w$]*,javaResourceLimits:[A-Za-z_$][\\w$]*,javaStaticCompiler:!0\}\);/g;
const readyBroadcastMatches=source.match(readyBroadcast)||[];
if(readyBroadcastMatches.length===1) {
  source=source.replace(readyBroadcast,"void 0;");
  writeFileSync(jsFile,source);
} else if(readyBroadcastMatches.length!==0) {
  throw Error("Unexpected Java ready broadcast shape");
}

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
