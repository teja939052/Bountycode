import {generate} from "./golden_parametric.mjs";
import {mkdirSync,writeFileSync,readFileSync,readdirSync,existsSync} from "node:fs";
import {resolve} from "node:path";
import {fileURLToPath} from "node:url";
const root=fileURLToPath(new URL("../app/data/intake/cresnel_v1/parametric/",import.meta.url));
const args=process.argv.slice(2);
if(args.length>1||args.some(x=>x!=="--check"))throw Error("Usage: node generate_golden_parametric.mjs [--check]");
const check=args.includes("--check"),expected=new Map(generate().map(b=>["batch_"+String(b.batch).padStart(2,"0")+".json",b]));
const existing=existsSync(root)?readdirSync(root).filter(n=>n.endsWith(".json")):[];
// Preflight every existing JSON before appending anything. Never overwrite intake.
for(const name of existing){
 if(!expected.has(name))throw Error("Unexpected intake file: "+name);
 const actual=JSON.parse(readFileSync(resolve(root,name),"utf8"));
 if(JSON.stringify(actual)!==JSON.stringify(expected.get(name)))throw Error("Intake differs from generator: "+name);
}
const present=new Set(existing),missing=[...expected.keys()].filter(n=>!present.has(n));
if(check&&missing.length)throw Error("Missing intake: "+missing.join(", "));
if(!check&&missing.length){
 mkdirSync(root,{recursive:true});
 for(const name of missing)writeFileSync(resolve(root,name),JSON.stringify(expected.get(name),null,2)+"\n",{flag:"wx"});
}
console.log(JSON.stringify({families:expected.size,existing:existing.length,created:check?0:missing.length,mode:check?"check":"append-only"}));
