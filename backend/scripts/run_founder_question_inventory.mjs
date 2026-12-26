// Run from any working directory: node backend/scripts/run_founder_question_inventory.mjs [--output report.json]
import {readFileSync,readdirSync,writeFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {resolve} from "node:path";
import {fileURLToPath} from "node:url";
import {SOURCES,TARGETS,audit,parametricSource} from "./founder_question_inventory.mjs";
const root=fileURLToPath(new URL("../",import.meta.url));
const args=process.argv.slice(2);
if(args.length!==0&&(args.length!==2||args[0]!=="--output"))throw Error("Usage: node run_founder_question_inventory.mjs [--output report.json]");
import {generate} from "./golden_parametric.mjs";
const expectedCount=generate(1).length;
const intake="app/data/intake/cresnel_v1/parametric/";
const inputs=[...SOURCES];
const missing=[];
let discoveryFailed=false;
try{
 const names=readdirSync(resolve(root,intake)).filter(n=>n.endsWith(".json")).sort();
 const indexes=names.map(n=>/^batch_(\d+)\.json$/.exec(n));
 if(indexes.some(m=>!m))throw Error("Unexpected parametric JSON filename");
 const nums=indexes.map(m=>Number(m[1]));
 const present=new Set(nums);
 if(present.size!==nums.length)throw Error("Duplicate parametric batch number");
 if(nums.some(n=>!Number.isSafeInteger(n)||n<1||n>1000))throw Error("Invalid parametric batch number");
 for(let i=1;i<=Math.max(expectedCount,...nums);i++){inputs.push(parametricSource(i));if(!present.has(i))missing.push(i);}
}catch(e){discoveryFailed=true;console.error("Parametric inventory unavailable:",String(e));for(let i=1;i<=expectedCount;i++)inputs.push(parametricSource(i));}
const rows=inputs.map(([path,domain])=>{
 try{
  const raw=readFileSync(resolve(root,path));
  const sha=createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex");
  return {path,domain,sha,payload:JSON.parse(raw.toString("utf8").replace(/^\uFEFF/,""))};
 }catch(e){return {path,domain,error:String(e)};}
});
const report=audit(rows);
report.raw_target_comparison=Object.entries(TARGETS).map(([domain,target])=>({domain,target,raw:report.domains[domain].raw,raw_shortfall:Math.max(0,target-report.domains[domain].raw)}));
report.expected_parametric_batches=expectedCount;
report.missing_parametric_batches=missing;
report.parametric_discovery_failed=discoveryFailed;
const json=JSON.stringify(report,null,2)+"\n";
if(args.length)writeFileSync(resolve(args[1]),json,{flag:"wx"});
console.log(json);
if(report.failed_sources||missing.length||discoveryFailed)process.exitCode=1;
