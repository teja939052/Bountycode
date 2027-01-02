// Run on an isolated, verified loopback runtime. Each sample creates a distinct
// Node process, Chromium process and fresh non-persistent browser context via
// smoke.mjs, with no prefetch, draft compile or prior student runs.
import {spawnSync} from "node:child_process";
import {mkdirSync,readFileSync,writeFileSync,renameSync} from "node:fs";
import {resolve,join} from "node:path";
import {fileURLToPath} from "node:url";
import {availableParallelism,totalmem} from "node:os";
import {extractColdSample,summarizeColdSamples} from "./cold-benchmark-metrics.mjs";
const [app,host]=process.argv.slice(2,4).map(value=>new URL(value).origin);
if(app===host||[app,host].some(x=>new URL(x).protocol!=="https:"||new URL(x).hostname!=="127.0.0.1"))throw Error("Distinct HTTPS loopback origins required");
const out=resolve(process.argv[4]||"cold-benchmark");
const inventorySha256=process.env.BOUNTYFORGE_EXPECT_COLD_INVENTORY_SHA;
if(!/^[a-f0-9]{64}$/.test(inventorySha256||""))throw Error("Supply verified packaged inventory SHA-256");
const count=Number(process.env.BOUNTYFORGE_COLD_SAMPLES||20),target=Number(process.env.BOUNTYFORGE_COLD_TARGET_MS||1000);
const languages=(process.env.BOUNTYFORGE_COLD_LANGUAGES||"c,cpp,python,java").split(",");
if(!languages.length||new Set(languages).size!==languages.length||languages.some(x=>!["c","cpp","python","java"].includes(x)))throw Error("Invalid cold language schedule");
summarizeColdSamples([],count,target); // fail before launching an invalid schedule
const expectedStaticJava=process.env.BOUNTYFORGE_EXPECT_STATIC_JAVA==="true";
const expectCcSplit=process.env.BOUNTYFORGE_EXPECT_CC_SPLIT==="true";
mkdirSync(out);
const records=Object.fromEntries(languages.map(language=>[language,[]]));
function save(){
 const summary=Object.fromEntries(languages.map(language=>[language,summarizeColdSamples(records[language],count,target)]));
 const body={inventorySha256,app,host,browser:"chromium",scope:"isolated loopback; distinct Chromium process/context per first run; no intentional prewarm; no DOM click or CDN/mobile claim",
   runner:{platform:process.platform,arch:process.arch,threads:availableParallelism(),memoryBytes:totalmem()},staticJava:expectedStaticJava,expectCcSplit,summary,records};
 writeFileSync(join(out,"summary.json.tmp"),JSON.stringify(body,null,2)+"\n");renameSync(join(out,"summary.json.tmp"),join(out,"summary.json"));
 return summary;
}
for(const language of languages){
 for(let sample=1;sample<=count;sample++){
  const reportFile=join(out,language+"-"+String(sample).padStart(2,"0")+".json");
  const started=performance.now();
  const result=spawnSync(process.execPath,[fileURLToPath(new URL("./smoke.mjs",import.meta.url)),app,host],{
   stdio:"inherit",timeout:360000,env:{...process.env,BOUNTYFORGE_BROWSER:"chromium",BOUNTYFORGE_LANGUAGES:language,BOUNTYFORGE_MODE:"correctness",
    BOUNTYFORGE_CASE:"stdin and standard libraries",BOUNTYFORGE_CASES:"",BOUNTYFORGE_REPETITIONS:"1",
    BOUNTYFORGE_JAVA_SPEED_SAMPLES:"0",BOUNTYFORGE_JAVA_IMMEDIATE_SAMPLES:"0",BOUNTYFORGE_REQUIRE_JAVA_SPEED_GATE:"false",
    BOUNTYFORGE_EXPECT_EARLY_JAVA_MODULES:"false",BOUNTYFORGE_LOOPBACK_HARNESS:"true",BOUNTYFORGE_REPORT:reportFile}
  });
  const processWallMs=Math.round(performance.now()-started);
  let row;
  try{
   if(result.status!==0)throw Error("Smoke subprocess failed: "+String(result.error??result.signal??result.status));
   const report=JSON.parse(readFileSync(reportFile,"utf8"));
   row={sample,pass:true,processWallMs,...extractColdSample(report,{language,inventorySha256,app,host,expectedStaticJava,expectCcSplit})};
  }catch(error){row={sample,pass:false,processWallMs,error:String(error).slice(0,2000)};}
  records[language].push(row);
  console.log("COLD_SAMPLE",JSON.stringify({language,...row}));
  save();
  if(!row.pass)break; // do not waste another 19 full builds on a blocked language
 }
}
const summary=save();
console.log("COLD_SPEED",JSON.stringify(summary));
if(Object.values(summary).some(s=>!s.complete))process.exitCode=1;
if(process.env.BOUNTYFORGE_REQUIRE_COLD_SPEED_GATE==="true"&&Object.values(summary).some(s=>!s.speedPass))process.exitCode=1;
