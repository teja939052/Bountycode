// Requires Playwright and a deployed runner with an allowlisted application origin.
import { chromium, firefox, webkit } from "playwright";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {assertPreparedRunEvidence,summarizePrimeSpeed,PRIME_SPEED_PREFIX} from "./java/prime-browser-metrics.mjs";
import {validateOracle} from "./java/java-parity-fixtures.mjs";
import {dispatchFixtures} from "./java/dispatch-parity-fixtures.mjs";
import {groups as ccFunctions,functionLabels,loadHarness} from "./cc-function-fixtures.mjs";
import {startLoopbackParent} from "./loopback-parent.mjs";
import {assertPythonReadyProfile,summarizePythonWarm,PYTHON_WARM_PREFIX,pythonWarmInput} from "./python-prime-metrics.mjs";
import {STRING_CODER_FIXTURE,nativeStringCoderOracle} from "./java/string-coder-parity.mjs";
import {scannerReferenceFixtures,triangularReferenceFixtures} from "./reference-runtime-fixtures.mjs";
import {CC_WARM_SPEED_PREFIX,validateCcWarmSample,summarizeCcWarmSpeed} from "./cc-warm-metrics.mjs";
const [app,host]=process.argv.slice(2).map(s=>new URL(s).origin);
const languages=(process.env.BOUNTYFORGE_LANGUAGES||"c,cpp,python,java").split(",").map(s=>s.trim()).filter(Boolean);
const repetitions=Number(process.env.BOUNTYFORGE_REPETITIONS||1);
if(!Number.isInteger(repetitions)||repetitions<1||repetitions>100) throw Error("Repetitions must be 1–100");
const mode=process.env.BOUNTYFORGE_MODE||"correctness";
if(!["correctness","repeat","both","java-parity","java-stress","java-security","java-dispatch","java-prime","python-prime","cc-warm","cc-function","cc-pch"].includes(mode)) throw Error("Unknown certification mode");
if(!languages.length||languages.some(l=>!["c","cpp","python","java"].includes(l))) throw Error("Invalid language selection");
const evidence=[];
let inventorySha256=null;
const ignoredCertificateErrors=process.env.BROWSER_IGNORE_CERT_ERRORS==="true";
const selectedCase=process.env.BOUNTYFORGE_CASE;
const selectedCases=(process.env.BOUNTYFORGE_CASES||"").split("|").filter(Boolean);
if((mode==="java-parity"||mode==="java-stress"||mode==="java-security"||mode==="java-dispatch"||mode==="java-prime"||mode==="python-prime"||mode==="cc-warm"||mode==="cc-pch")&&(selectedCase||selectedCases.length))throw Error("Do not filter certification schedules; use parity shards instead");
const ccFunction=mode==="cc-function";
const ccPch=mode==="cc-pch";
const ccWarm=mode==="cc-warm"||ccFunction||ccPch;
const expectCcSplit=process.env.BOUNTYFORGE_EXPECT_CC_SPLIT==="true";
const ccWarmSpeedSamples=Number(process.env.BOUNTYFORGE_CC_WARM_SPEED_SAMPLES||0);
if(!Number.isInteger(ccWarmSpeedSamples)||ccWarmSpeedSamples!==0&&(mode!=="cc-warm"||!expectCcSplit||process.env.BOUNTYFORGE_LOOPBACK_HARNESS!=="true"||ccWarmSpeedSamples<20||ccWarmSpeedSamples>100))throw Error("Native warm speed qualification requires 20–100 isolated split-runtime pairs");
if((ccFunction||ccPch)&&!expectCcSplit)throw Error("C/C++ function/PCH certification requires split runtime");
if(ccPch&&(languages.length!==1||languages[0]!=="cpp"||repetitions!==1))throw Error("PCH qualification requires one C++ schedule");
if(ccFunction&&(selectedCase||selectedCases.length))throw Error("Do not filter function certification");
if(ccWarm&&(languages.some(l=>l!=="c"&&l!=="cpp")||new Set(languages).size!==languages.length||repetitions!==1))throw Error("cc-warm requires unique C/C++ languages and one schedule per browser");
const nodeDeadlineMs=Number(process.env.BOUNTYFORGE_NODE_DEADLINE_MS||330000);
if(!Number.isSafeInteger(nodeDeadlineMs)||nodeDeadlineMs<15000||nodeDeadlineMs>600000) throw Error("Invalid independent watchdog deadline");
let activeWatchdog;
let watchdogFailed=false;
const splitJava=process.env.BOUNTYFORGE_JAVA_SPLIT_WORKERS==="true";
const primeJava=mode==="java-prime";
const pythonPrime=mode==="python-prime";
const pythonWarmSamples=pythonPrime?Number(process.env.BOUNTYFORGE_PYTHON_WARM_SAMPLES||20):0;
const pythonPrimePauseMs=Number(process.env.BOUNTYFORGE_PYTHON_PRIME_PAUSE_MS||5000);
if(pythonPrime){
  if(languages.length!==1||languages[0]!=="python"||repetitions!==1||
     !Number.isSafeInteger(pythonPrimePauseMs)||pythonPrimePauseMs<1000||pythonPrimePauseMs>45000)throw Error("Python prime verification requires a bounded single-language schedule");
  summarizePythonWarm([],pythonWarmSamples);
}
const earlyJavaModules=process.env.BOUNTYFORGE_EXPECT_EARLY_JAVA_MODULES==="true";
if(earlyJavaModules&&!primeJava)throw Error("Early Java module qualification requires prime schedule");
const primePauseMs=Number(process.env.BOUNTYFORGE_PRIME_PAUSE_MS||20000);
const primeSpeedSamples=Number(process.env.BOUNTYFORGE_JAVA_SPEED_SAMPLES||0);
const primeImmediateSamples=Number(process.env.BOUNTYFORGE_JAVA_IMMEDIATE_SAMPLES||0);
if(!Number.isSafeInteger(primeImmediateSamples)||primeImmediateSamples<0||primeImmediateSamples>20||primeImmediateSamples>0&&!primeSpeedSamples)throw Error("Immediate repeats require the prepared speed schedule");
const primeSpeedTargetMs=Number(process.env.BOUNTYFORGE_JAVA_SPEED_TARGET_MS||250);
const strictPrimeSpeed=process.env.BOUNTYFORGE_REQUIRE_JAVA_SPEED_GATE==="true";
if(!Number.isInteger(primeSpeedSamples)||primeSpeedSamples!==0&&(!primeJava||primeSpeedSamples<20||primeSpeedSamples>100))throw Error("Prime speed schedule requires 20–100 samples in java-prime mode");
if(!Number.isFinite(primeSpeedTargetMs)||primeSpeedTargetMs<=0||strictPrimeSpeed&&!primeSpeedSamples)throw Error("Invalid Java speed gate");
if(primeJava&&(!splitJava||languages.length!==1||languages[0]!=="java"||repetitions!==1||!Number.isInteger(primePauseMs)||primePauseMs<1000||primePauseMs>45000))throw Error("Prime certification requires one split Java schedule and a bounded preparation pause");
const loopbackHarness=process.env.BOUNTYFORGE_LOOPBACK_HARNESS==="true";
if(pythonPrime&&!loopbackHarness)throw Error("Python prime certification requires isolated loopback");
if(loopbackHarness&&([app,host].some(origin=>new URL(origin).hostname!=="127.0.0.1"||new URL(origin).protocol!=="https:")||app===host))throw Error("Harness requires distinct HTTPS loopback origins");
const staticJava=process.env.BOUNTYFORGE_EXPECT_STATIC_JAVA==="true";
if(staticJava&&!splitJava)throw Error("Static compiler requires split Java");
const resourceLimits=process.env.BOUNTYFORGE_JAVA_RESOURCE_LIMITS==="true";
if(mode==="java-security"&&(!resourceLimits||!splitJava||languages.length!==1||languages[0]!=="java"))throw Error("Security suite requires bounded split Java");
if(mode==="java-dispatch"&&(!resourceLimits||!splitJava||languages.length!==1||languages[0]!=="java"||repetitions!==1||process.env.BOUNTYFORGE_LOOPBACK_HARNESS!=="true"))throw Error("Dispatch suite requires one bounded isolated Java schedule");
if(mode==="java-stress"&&(languages.length!==1||languages[0]!=="java"||!splitJava))throw Error("Java stress requires Java-only split workers");
const freshJava=process.env.BOUNTYFORGE_JAVA_FRESH_REACTOR==="true";
if(primeJava&&(!resourceLimits||freshJava))throw Error("Prime certification requires resource-limited disposable Java");
const sharedJavaModules=process.env.BOUNTYFORGE_JAVA_SHARE_MODULES==="true";
if(sharedJavaModules&&(!splitJava||freshJava||!languages.includes("java")))throw Error("Module handoff requires persistent split Java");
const expectMethodProfile=process.env.BOUNTYFORGE_EXPECT_METHOD_PROFILE==="true";
const expectExecutionProfile=process.env.BOUNTYFORGE_EXPECT_EXECUTION_DIAGNOSTIC==="true";
const expectStringCoder=process.env.BOUNTYFORGE_EXPECT_STRING_CODER_INTRINSICS==="true";
if(expectStringCoder&&(!loopbackHarness||!primeJava||expectExecutionProfile||expectMethodProfile))throw Error("String coder intrinsic qualification requires noninstrumented isolated prime Java schedule");
if(expectExecutionProfile&&(!loopbackHarness||!primeJava||expectMethodProfile||primeSpeedSamples||primeImmediateSamples))throw Error("Guest method entry diagnostics require only the isolated nine-case prime correctness schedule; no speed qualification");
if(expectMethodProfile && (!splitJava||!languages.includes("java"))) throw Error("Method profile verification requires split Java");
const referenceScanner=process.env.BOUNTYFORGE_VERIFY_REFERENCE_SCANNER==="true";
const referenceTriangular=process.env.BOUNTYFORGE_VERIFY_REFERENCE_TRIANGULAR==="true";
if(referenceScanner&&(!loopbackHarness||!primeJava||expectExecutionProfile||expectMethodProfile||expectStringCoder))throw Error("Scanner reference checks require normal isolated prime Java");
if(referenceTriangular&&(!loopbackHarness||!pythonPrime))throw Error("Triangular reference checks require normal isolated prime Python");
const referenceFixtures=referenceScanner?scannerReferenceFixtures():referenceTriangular?triangularReferenceFixtures():[];
const report=process.env.BOUNTYFORGE_REPORT||`bountyforge-${process.env.BOUNTYFORGE_BROWSER||"chromium"}-${languages.join("-")}.json`;
const {writeFileSync,renameSync,readFileSync}=await import("node:fs");
let parityCases=[],oracleSha256=null;
if(mode==="java-parity"){
  if(languages.length!==1||languages[0]!=="java"||!splitJava)throw Error("Java parity requires Java-only split workers");
  if(!process.env.BOUNTYFORGE_NATIVE_ORACLE)throw Error("Set BOUNTYFORGE_NATIVE_ORACLE to a completed native oracle");
  const bytes=readFileSync(process.env.BOUNTYFORGE_NATIVE_ORACLE);
  oracleSha256=createHash("sha256").update(bytes).digest("hex");
  parityCases=validateOracle(JSON.parse(bytes.toString("utf8")));
  const offset=Number(process.env.BOUNTYFORGE_PARITY_OFFSET||0);
  const count=Number(process.env.BOUNTYFORGE_PARITY_COUNT||250);
  if(!Number.isInteger(offset)||!Number.isInteger(count)||offset<0||count<1||offset+count>250)throw Error("Invalid parity shard");
  parityCases=parityCases.slice(offset,offset+count);
}
function saveReport(complete=false) {
  const summary=languages.map(language=>{
    const runs=evidence.filter(r=>r.language===language&&r.label==="stdin and standard libraries");
    const times=runs.filter(r=>r.pass&&r.repetition>1).map(r=>r.durationMs).sort((a,b)=>a-b);
    const q=p=>times.length?times[Math.ceil(times.length*p)-1]:null;
    return {language,attempted:runs.length,passed:runs.filter(r=>r.pass).length,firstMs:runs[0]?.durationMs??null,repeatP50Ms:q(.5),repeatP95Ms:q(.95)};
  });
  writeFileSync(report+".tmp",JSON.stringify({app,host,browser:browserName,repetitions,languages,mode,expectCcSplit,splitJava,staticJava,sharedJavaModules,earlyJavaModules,resourceLimits,expectMethodProfile,expectStringCoder,referenceFixtures:referenceFixtures.map(f=>f[0]),...(expectExecutionProfile?{diagnosticOnly:true,qualification:false}:{}),complete,oracleSha256,inventorySha256,ignoredCertificateErrors,primeJava,primePauseMs:primeJava?primePauseMs:null,loopbackHarness,
    pythonWarm:pythonPrime?summarizePythonWarm(evidence,pythonWarmSamples):null,
    primeSpeed:primeSpeedSamples?summarizePrimeSpeed(evidence,primeSpeedSamples,primeSpeedTargetMs):null,strictPrimeSpeed,
    primeImmediate:primeImmediateSamples?{scheduled:primeImmediateSamples,attempted:evidence.filter(r=>r.label.startsWith("prime:immediate ")).length,
      samples:evidence.filter(r=>r.label.startsWith("prime:immediate ")).map(r=>({label:r.label,pass:r.pass,browserRunMs:r.browserRunMs,guestVmPrepared:r.profile?.guestVmPrepared,guestVmWaitMs:r.profile?.guestVmWaitMs,guestVmFallback:r.profile?.guestVmFallback}))}:null,
    ccPch:ccPch?{scheduled:7,attempted:evidence.length,passed:evidence.filter(r=>r.pass).length,fullSuite:evidence.length===7&&evidence.every(r=>r.pass)}:null,
    ccWarm:mode==="cc-warm"?{scheduled:languages.length*(10+2*ccWarmSpeedSamples),attempted:evidence.length,passed:evidence.filter(r=>r.pass).length,fullSuite:evidence.length===languages.length*(10+2*ccWarmSpeedSamples)&&evidence.every(r=>r.pass)}:null,
    ccWarmSpeed:ccWarmSpeedSamples?summarizeCcWarmSpeed(evidence,languages,ccWarmSpeedSamples):null,
    parity:mode==="java-parity"?{selected:parityCases.map(c=>({id:c.id,sha256:c.sha256})),attempted:evidence.length,passed:evidence.filter(r=>r.pass).length,fullSuite:parityCases.length===250&&evidence.length===250&&evidence.every(r=>r.pass)}:null,stress:mode==="java-stress"?{scheduled:100,attempted:evidence.length,passed:evidence.filter(r=>r.pass).length,fullSuite:evidence.length===100&&evidence.every(r=>r.pass)}:null,security:mode==="java-security"?{scheduled:5,attempted:evidence.length,passed:evidence.filter(r=>r.pass).length,fullSuite:evidence.length===5&&evidence.every(r=>r.pass)}:null,summary,evidence},null,2));
  renameSync(report+".tmp",report);
}
const browserName=(process.env.BOUNTYFORGE_BROWSER||"chromium").toLowerCase();
const browserType={chromium,chrome:chromium,firefox,webkit,msedge:chromium}[browserName];
if(!browserType) throw new Error(`Unsupported BOUNTYFORGE_BROWSER: ${browserName}`);
const launchOptions={headless:true,args:process.env.BROWSER_IGNORE_CERT_ERRORS==="true"?["--ignore-certificate-errors"]:[]};
if(process.env.BOUNTYFORGE_EXECUTABLE_PATH) launchOptions.executablePath=process.env.BOUNTYFORGE_EXECUTABLE_PATH;
if(browserName==="msedge"||browserName==="chrome") launchOptions.channel=browserName;
const browser=await browserType.launch(launchOptions);
const context=await browser.newContext({ignoreHTTPSErrors:ignoredCertificateErrors});
const page=await context.newPage();
let closeLoopbackParent;
let lifecycle=[];
function lifecycleEvent(kind,url="") {
  const item={kind,url,ms:Math.round(performance.now())};
  lifecycle.push(item); if(lifecycle.length>64)lifecycle.shift();
  console.error("PAGE_LIFECYCLE",JSON.stringify(item));
}
page.on("crash",()=>lifecycleEvent("crash",page.url()));
page.on("close",()=>lifecycleEvent("close",page.url()));
page.on("framenavigated",frame=>{if(frame===page.mainFrame())lifecycleEvent("main-navigation",frame.url());});
browser.on("disconnected",()=>lifecycleEvent("browser-disconnected"));
page.on("requestfailed",r=>{if(r.url().startsWith(host+"/"))console.error("RUNTIME_REQUEST_FAILED",r.url(),r.failure()?.errorText);});
page.on("response",r=>{if(r.url().startsWith(host+"/")&&r.status()>=400)console.error("RUNTIME_HTTP_ERROR",r.status(),r.url());});
page.on("pageerror",e=>console.error("PAGE_ERROR",String(e)));
page.on("console",m=>{if(m.type()==="error")console.error("BROWSER_CONSOLE",m.text().slice(0,1000));});
// Independent Node clock: renderer timers and page.evaluate may stall together.
// This watchdog is certification infrastructure, NOT evidence of guest cancellation.
page.on("console",msg=>{
  const stagePrefix="BOUNTYFORGE_STAGE ";
  if(activeWatchdog&&msg.text().startsWith(stagePrefix)){
    try{const item=JSON.parse(msg.text().slice(stagePrefix.length));if(typeof item.stage==="string"&&item.stage.length<=100&&activeWatchdog.stages.length<256)activeWatchdog.stages.push({stage:item.stage,ms:Math.round(performance.now()-activeWatchdog.started)});}catch{}
    return;
  }
  const prefix="BOUNTYFORGE_PHASE ";
  const line=msg.text();
  if(!activeWatchdog||!line.startsWith(prefix))return;
  try{
    const event=JSON.parse(line.slice(prefix.length));
    if(typeof event.phase!=="string")return;
    activeWatchdog.phases.push({phase:event.phase,ms:Math.round(performance.now()-activeWatchdog.started)});
    if((event.phase==="running"||event.phase==="executing")&&!activeWatchdog.running){
      activeWatchdog.running=true;
      activeWatchdog.arm(15000);
    }
  }catch{/* diagnostic logging must never prevent the watchdog */}
});
const programs=[
  ["c", '#include <stdio.h>\nint main(){int x;scanf("%d",&x);int *p=&x;printf("%d\\n",*p+1);}',"41\n","42"],
  ["cpp", '#include <iostream>\n#include <vector>\n#include <algorithm>\nint main(){int x;std::cin>>x;std::vector<int> a={x,42};std::sort(a.begin(),a.end());std::cout<<a.back();}',"41\n","42"],
  ["python", 'from collections import Counter\nprint(int(input())+len(Counter("a")))',"41\n","42"],
  ["java", 'import java.util.*; public class Main {public static void main(String[] args){Scanner s=new Scanner(System.in);PriorityQueue<Integer> q=new PriorityQueue<>();q.add(s.nextInt());q.add(42);q.poll();System.out.println(q.peek());}}',"41\n","42"]
];
const errors={c:"int main( {",cpp:"int main( {",python:"def broken(",java:"public class Main { invalid }"};
const loops={c:"int main(){while(1){} }",cpp:"int main(){while(1){} }",python:"while True: pass",java:"public class Main {public static void main(String[] args){while(true){}}}"};
const empty={
  c:'#include <stdio.h>\nint main(){printf("%d",getchar()==EOF);}',
  cpp:'#include <iostream>\nint main(){std::cout<<(std::cin.get()==EOF);}',
  python:'import sys\nprint(int(sys.stdin.read()==""))',
  java:'public class Main {public static void main(String[] args) throws Exception{System.out.println(System.in.read()==-1?1:0);}}'
};
let failures=0;
async function run(language,code,stdin,precompile=false,trace=false) {
  const started=performance.now();
  lifecycle=[];
  let timer;
  let resolveDeadline;
  const timeout=new Promise(resolve=>{resolveDeadline=resolve;});
  const state={started,phases:[],stages:[],running:false,arm(ms){
    clearTimeout(timer);
    timer=setTimeout(()=>{
      watchdogFailed=true;
      resolveDeadline({error:"Independent Node watchdog expired; browser cancellation NOT verified",watchdog:true,phases:[...state.phases],stages:[...state.stages]});
    },Math.max(0,Math.min(ms,nodeDeadlineMs-(performance.now()-started))));
  }};
  activeWatchdog=state;
  state.arm(nodeDeadlineMs);
  try {
    return await Promise.race([timeout,page.evaluate(({host,language,code,stdin,splitJava,freshJava,sharedJavaModules,earlyJavaModules,resourceLimits,staticJava,ccWarm,expectCcSplit,primeJava,pythonPrime,precompile,expectExecutionProfile,expectStringCoder,trace})=>new Promise((resolve,reject)=>{
    const id=crypto.randomUUID(), protocol="bountyforge-v1";
    const reuseJava=language==="java"&&splitJava;
    const reusePython=language==="python"&&pythonPrime;
     const reuse= reuseJava || reusePython || (ccWarm&&(language==="c"||language==="cpp"));
    const selector=reuseJava?"iframe[data-java-certification]":reusePython?"iframe[data-python-certification]":`iframe[data-cc-certification="${language}"]`;
    const existing=reuse?document.querySelector(selector):null;
    const frame=existing||document.createElement("iframe");
    if(reuseJava)frame.dataset.javaCertification="true";
     else if(reusePython)frame.dataset.pythonCertification="true";
    else if(reuse)frame.dataset.ccCertification=language;
    frame.sandbox.add("allow-scripts","allow-same-origin");
    frame.hidden=true;
    if(!existing)frame.src=host+(language==="java"?"/ristretto/bountyforge/":"/bountyforge/");
    let sent=false;
    let runSentAt;
    let handshake;
    let helloRetry;
    let profile=null;
    let compilerProfile=null;
    let executionProfile=null;
    let progress=[];
    let phases=[];
    let stages=[];
    const started=performance.now();
    const cleanup=(discard=false)=>{clearTimeout(timer);clearTimeout(handshake);clearInterval(helloRetry);removeEventListener("message",receive);if(!reuse||discard)frame.remove();};
    const fail=(error,result)=>{cleanup(true);resolve({error,result,profile,compilerProfile,executionProfile,progress,phases,stages});};
    const sendHello=()=>frame.contentWindow?.postMessage({protocol,type:"hello"},host);
    const receive=e=>{
      if(e.source!==frame.contentWindow||e.origin!==host||e.data?.protocol!==protocol)return;
      if(e.data.type==="ready"&&!sent){if((language==="c"||language==="cpp")&&Boolean(e.data.ccSplitWorkers)!==expectCcSplit){fail("Requested C/C++ split mode not deployed");return;}if(reusePython&&(e.data.pythonSingleUse!==true||e.data.pythonPrime!==true||e.data.pythonPersistent!==false)){fail("Requested single-use Python prime runtime not deployed");return;}if(reuseJava&&(e.data.javaSplitWorkers!==true||Boolean(e.data.javaFreshReactor)!==freshJava||Boolean(e.data.javaSharedModules)!==sharedJavaModules||Boolean(e.data.javaResourceLimits)!==resourceLimits||Boolean(e.data.javaStaticCompiler)!==staticJava||Boolean(e.data.javaExecutionDiagnostic)!==expectExecutionProfile||Boolean(e.data.javaStringCoderIntrinsics)!==expectStringCoder||(primeJava&&e.data.javaPrimeVm!==true)||(earlyJavaModules&&e.data.javaEarlyModules!==true))){fail("Requested Java runtime mode not deployed");return;}sent=true;clearTimeout(handshake);clearInterval(helloRetry);phases.push({phase:"handshake",ms:Math.round(performance.now()-started)});runSentAt=performance.now();frame.contentWindow.postMessage({protocol,type:precompile?"precompile":"run",id,language,code,stdin:precompile?"":stdin,trace,...((primeJava||reusePython)?{prepareNext:true}:{})},host);}
      if(e.data.id!==id)return;
      if(e.data.type==="runtime-progress") { progress.push({loaded:e.data.loaded,total:e.data.total,cached:Boolean(e.data.cached)}); console.log("PROGRESS",language,e.data.loaded,"/",e.data.total,e.data.cached?"cached":"network"); }
      if(e.data.type==="runtime-profile") profile=e.data.phases||null;
      if(e.data.type==="runtime-stage"&&typeof e.data.stage==="string"&&e.data.stage.length<=100&&stages.length<256){const item={stage:e.data.stage,ms:Math.round(performance.now()-started)};stages.push(item);console.log("BOUNTYFORGE_STAGE "+JSON.stringify(item));}
      if(e.data.type==="runtime-compiler-profile" && e.data.record?.diagnosticOnly===true && e.data.record?.qualification===false) compilerProfile=e.data.record;
      if(e.data.type==="runtime-execution-profile"){
        if(!expectExecutionProfile||executionProfile!==null){fail("Unexpected or duplicate guest method profile");return;}
        executionProfile=e.data.record;
      }
      if(e.data.type==="phase") {
        phases.push({phase:e.data.phase,ms:Math.round(performance.now()-started)});
        console.log("BOUNTYFORGE_PHASE "+JSON.stringify({phase:e.data.phase}));
      }
      if(e.data.type==="precompiled"&&precompile){cleanup();resolve({precompiled:true,profile,compilerProfile,executionProfile,progress,phases,stages,browserRunMs:runSentAt===undefined?null:performance.now()-runSentAt});}
      if(e.data.type==="result"){cleanup(e.data.result?.exit_code===124&&!(expectCcSplit&&ccWarm&&e.data.result?.cc_guest_timeout===true));resolve({result:e.data.result,profile,compilerProfile,executionProfile,progress,phases,stages,browserRunMs:runSentAt===undefined?null:performance.now()-runSentAt});}
      if(e.data.type==="unavailable"){fail("runtime unavailable",e.data.result);}
    };
    const timer=setTimeout(()=>fail("host deadline exceeded"),315000);
    handshake=setTimeout(()=>fail("runtime handshake deadline exceeded"),60000);
    addEventListener("message",receive); if(existing)sendHello();else {frame.addEventListener("load",sendHello,{once:true}); document.body.append(frame);}
    helloRetry=setInterval(()=>{if(!sent)sendHello();},1000);
  }),{host,language,code,stdin,splitJava,freshJava,sharedJavaModules,earlyJavaModules,resourceLimits,staticJava,ccWarm,expectCcSplit,primeJava,pythonPrime,precompile,expectExecutionProfile,expectStringCoder,trace})]);
  } catch(error) {
    return {error:String(error),phases:[...state.phases],stages:[...state.stages],lifecycle:[...lifecycle]};
  } finally {
    clearTimeout(timer);
    activeWatchdog=undefined;
  }
}
try {
  if(loopbackHarness)closeLoopbackParent=await startLoopbackParent(app,host,{
    keyPath:process.env.BOUNTYFORGE_HARNESS_TLS_KEY,certPath:process.env.BOUNTYFORGE_HARNESS_TLS_CERT
  });
  const inventory=await page.request.get(host+"/runtime-inventory.json",{timeout:15000,ignoreHTTPSErrors:ignoredCertificateErrors,maxRedirects:0});
  assert.equal(inventory.status(),200,"Cannot bind report to runtime inventory");
  const bytes=await inventory.body();
  const listed=JSON.parse(bytes.toString("utf8"));
  assert.ok(Array.isArray(listed)&&listed.length>0,"Invalid runtime inventory");
  inventorySha256=createHash("sha256").update(bytes).digest("hex");
  saveReport();
  const navigation=await page.goto(app,{waitUntil:"domcontentloaded"});
  assert.equal(new URL(page.url()).origin,app,"Frontend redirected to a different origin");
  if(loopbackHarness){
    assert.equal(navigation?.status(),200,"Local HTTPS parent did not load");
    const peer=await navigation.serverAddr();
    assert.equal(peer?.ipAddress,"127.0.0.1","Parent must come from a real loopback network response");
    assert.equal(peer?.port,Number(new URL(app).port),"Unexpected parent socket");
    assert.equal(await page.evaluate(()=>isSecureContext),true,"Local parent is not a secure context");
    console.log("LOOPBACK_HTTPS_PARENT",JSON.stringify(peer));
  }
  if(primeJava||ccPch){
    const device=await page.evaluate(()=>({memory:navigator.deviceMemory??null,threads:navigator.hardwareConcurrency??null}));
    console.log("PREPARATION_DEVICE",JSON.stringify(device));
    assert.ok(device.memory>=8&&device.threads>=4,"Browser capacity is insufficient for the experimental background preparation; cannot qualify candidate");
  }
  for(const [language,code,stdin,expected] of programs.filter(([language])=>languages.includes(language))){
    const cases=[
      ["stdin and standard libraries",code,stdin,r=>{assert.equal(r.success,true);assert.equal(r.stdout.trim(),expected);}],
      ["empty input EOF",empty[language],"",r=>{assert.equal(r.success,true);assert.equal(r.stdout.trim(),"1");}],
      ["compile error",errors[language],"",r=>{assert.equal(r.success,false);assert.notEqual(r.exit_code,124);assert.ok(r.compile_error);assert.doesNotMatch(r.compile_error,/timed out|deadline exceeded|runtime unavailable/i);}],
      ["infinite loop",loops[language],"",r=>{assert.equal(r.success,false);assert.equal(r.exit_code,124);}]
    ];
    if(language==="java"&&splitJava&&mode!=="java-parity"&&mode!=="java-stress"&&mode!=="java-security"&&mode!=="java-dispatch"&&mode!=="java-prime") {
      cases.push(["static state and filesystem isolation",`import java.nio.file.*; public class Main { static int x=0; public static void main(String[] args) throws Exception { Path p=Path.of("/tmp/bountyforge-state"); System.out.println(++x + ":" + Files.exists(p)); Files.writeString(p,"private"); } }`,"",r=>{assert.equal(r.success,true);assert.equal(r.stdout.trim(),"1:false");}]);
      cases.push(cases[cases.length-1]);
      const cachedSource=`import java.util.*; public class Main { public static void main(String[] args) { Scanner s=new Scanner(System.in); System.out.println(s.nextInt()+1); } }`;
      cases.push(["compile-once execute-many (miss)",cachedSource,"10\n",r=>{assert.equal(r.success,true);assert.equal(r.stdout.trim(),"11");assert.equal(r.class_cache_hit,0,"first compile must miss the class cache");}]);
      cases.push(["compile-once execute-many (hit)",cachedSource,"41\n",r=>{assert.equal(r.success,true);assert.equal(r.stdout.trim(),"42");assert.equal(r.class_cache_hit,1,"second execution must reuse compiled class files");}]);
      // Use the actual application generator, not a hand-written equivalent.
      // Node's type stripping is test-only; no dynamic JavaScript in the runner.
      const {stripTypeScriptTypes}=await import("node:module");
      const harnessSource=readFileSync(new URL("../frontend/src/services/browserFunctionHarness.ts",import.meta.url),"utf8");
      const harnessJs=stripTypeScriptTypes(harnessSource,{mode:"strip"});
      const {buildFunctionProgram}=await import("data:text/javascript;base64,"+Buffer.from(harnessJs).toString("base64"));
      const solution="public class Solution {static int[] mix(int x,boolean b,int[] a,int[] c){return new int[]{x,b?1:0,a.length,c.length};}}";
      const contract={name:"mix",parameters:["int","bool","int[]","int[]"],returns:"int[]",receiver:"static"};
      const first=buildFunctionProgram("java",solution,contract,"[-2147483648,true,[1,2],[]]");
      const second=buildFunctionProgram("java",solution,contract,"[2147483647,false,[],[-3]]");
      assert.equal(first.code,second.code,"Function samples must compile identical source");
      cases.push(["Java function harness (miss)",first.code,first.stdin,r=>{assert.equal(r.success,true);assert.deepEqual(JSON.parse(r.stdout),[-2147483648,1,2,0]);assert.equal(r.class_cache_hit,0);}]);
      cases.push(["Java function harness (hit)",second.code,second.stdin,r=>{assert.equal(r.success,true);assert.deepEqual(JSON.parse(r.stdout),[2147483647,0,0,1]);assert.equal(r.class_cache_hit,1);}]);
    }
    const schedule=[];
    if(primeJava){
      const scanner='import java.util.Scanner; public class Main { public static void main(String[] args) { System.out.println(new Scanner(System.in).nextInt()+1); } }';
      const isolation='import java.nio.file.*; public class Main { static int n=0; public static void main(String[] args) throws Exception { Path p=Path.of("/tmp/bountyforge-prime-fixture"); System.out.println(++n+":"+Files.exists(p)); Files.writeString(p,"fixture"); } }';
      const recursive='public class Main { static int f(int n){return n<2?1:n*f(n-1);} public static void main(String[] args){System.out.println(f(5));} }';
      const success=(expected,hit)=>r=>{assert.equal(r.success,true);assert.equal(r.exit_code,0);assert.equal(r.stdout.trim(),expected);if(hit!==undefined)assert.equal(r.class_cache_hit,hit);};
      const primeCases=[
        ["prime:scanner first",scanner,"41\n",success("42",0)],
        ["prime:scanner ready",scanner,"7\n",success("8",1)],
        ["prime:isolation miss",isolation,"",success("1:false",0)],
        ["prime:isolation ready",isolation,"",success("1:false",1)],
        ["prime:recursive source",recursive,"",success("120",0)],
        ["prime:compile failure",errors.java,"",r=>{assert.equal(r.success,false);assert.notEqual(r.exit_code,124);assert.ok(r.compile_error);assert.doesNotMatch(r.compile_error,/timed out|deadline exceeded|runtime unavailable/i);}],
        ["prime:loop timeout",loops.java,"",r=>{assert.equal(r.success,false);assert.equal(r.exit_code,124);}],
        ["prime:recovery",scanner,"-4\n",success("-3")],
        ["prime:recovery ready",scanner,"5\n",success("6",1)],
      ];
      for(const test of primeCases)schedule.push({test,repetition:1});
      // All speed samples change stdin and require the very same source cache.
      // The preparation pause is excluded from the browser-side timing.
      for(let i=1;i<=primeSpeedSamples;i++){
        const input=i%2===0?-1000-i:1000+i;
        schedule.push({test:[PRIME_SPEED_PREFIX+i+" ready",scanner,String(input)+"\n",success(String(input+1),1)],repetition:1});
      }
      for(let i=1;i<=primeImmediateSamples;i++){
        const input=2000+i;
        schedule.push({test:["prime:immediate "+i,scanner,String(input)+"\n",success(String(input+1),1)],repetition:1});
      }
      if(expectStringCoder){
        const oracle=nativeStringCoderOracle();
        console.log("JAVA_STRING_CODER_NATIVE_ORACLE",JSON.stringify({jdk:oracle.major,sha256:createHash("sha256").update(oracle.stdout).digest("hex")}));
        schedule.push({test:["prime:string coder Unicode native parity",STRING_CODER_FIXTURE,"",r=>{
          assert.equal(r.success,true);assert.equal(r.exit_code,0);
          assert.equal(r.stdout.replace(/\r\n/g,"\n"),oracle.stdout,"Actual pinned browser and native JDK outputs differ");
        }],repetition:1});
      }
      for(const test of referenceFixtures)schedule.push({test,repetition:1});
    }else if(pythonPrime){
      const success=(expected,ready)=> (r,e)=>{
        assert.equal(r.success,true);assert.equal(r.exit_code,0);assert.equal(r.stdout.trim(),expected);
        if(ready)assertPythonReadyProfile(e.profile);
        else {
          assert.equal(e.profile?.pythonColdAtRun,1,"Expected fresh cold interpreter");
          assert.equal(e.profile?.pythonReadyAtRun,0);assert.equal(e.profile?.pythonPendingAtRun,0);
        }
      };
      const isolation='import builtins, os\np="/tmp/bountyforge-python-prime-fixture"\nprint(str(hasattr(builtins,"__bf_fixture"))+":"+str(os.path.exists(p)))\nbuiltins.__bf_fixture=1\nopen(p,"w").write("private")';
      const tests=[["python:first cold",code,stdin,success(expected,false)]];
      for(let i=1;i<=pythonWarmSamples;i++) tests.push([PYTHON_WARM_PREFIX+i,code,String(pythonWarmInput(i))+"\n",success(String(pythonWarmInput(i)+1),true)]);
      tests.push(
        ["python:isolation write",isolation,"",success("False:False",true)],
        ["python:isolation repeat",isolation,"",success("False:False",true)],
        ["python:compile failure",errors.python,"",r=>{assert.equal(r.success,false);assert.notEqual(r.exit_code,124);assert.ok(r.compile_error);assert.doesNotMatch(r.compile_error,/deadline exceeded|runtime unavailable/i);}],
        ["python:runtime SyntaxError",'raise SyntaxError("runtime sentinel")',"",r=>{assert.equal(r.success,false);assert.notEqual(r.exit_code,124);assert.ok(!r.compile_error);assert.match(r.stderr,/runtime sentinel/);}],
        ["python:loop timeout",loops.python,"",r=>{assert.equal(r.success,false);assert.equal(r.exit_code,124);}],
        ["python:recovery cold",code,"-9\n",success("-8",false)],
        ["python:recovery prepared",code,"1\n",success("2",true)],
        ["python:parsed AST and observed trace",'def f():\n    return "🙂" + "值"\nprint(f())',"",r=>{
          assert.equal(r.success,true);assert.equal(r.stdout.trim(),"🙂值");
          assert.equal(r.trace?.evidence,"runtime-trace");
          assert.ok(r.trace.events.some(e=>e.kind==="call"&&e.payload?.function==="f"));
          assert.ok(r.trace.events.every(e=>e.evidence==="runtime-trace"));
          const ast=r.trace.parsedSyntax;
          assert.equal(ast?.evidence,"parsed-ast");assert.equal(ast.parser,"CPython ast");assert.equal(ast.truncated,false);
          const constants=ast.nodes.filter(n=>n.kind==="Constant");
          assert.deepEqual(constants[0].span,{startLine:2,startColumn:12,endLine:2,endColumn:16});
          assert.deepEqual(constants[1].span,{startLine:2,startColumn:19,endLine:2,endColumn:22});
          assert.ok(ast.nodes.some(n=>n.kind==="Add"&&!n.span));
        },false,true],
        ["python:invalid AST source",errors.python,"",r=>{
          assert.equal(r.success,false);assert.ok(r.compile_error);assert.equal(r.trace?.parsedSyntax,undefined);
          assert.equal(r.trace?.evidence,"runtime-trace");
        },false,true]
      );
      for(const test of [...tests,...referenceFixtures])schedule.push({test,repetition:1});
    }else if(ccPch){
      const vec=n=>'#include <iostream>\n#include <vector>\nint main(){std::vector<int> a={2,3};std::cout<<a[0]+a[1]+'+n+';}';
      const array='#include <iostream>\n#include <array>\nint main(){std::array<int,2> a={2,3};std::cout<<a[0]+a[1]+5;}';
      const macros='#include <iostream>\n#include <cassert>\n#define NDEBUG\n#include <cassert>\nint main(){assert(false);std::cout<<11;}';
      const output=(expected,check)=> (r,e)=>{assert.equal(r.success,true);assert.equal(r.stdout.trim(),String(expected));check(e);};
      const noBuild=e=>assert.ok(!e.stages.some(s=>s.stage==="pch:build"),"Foreground Run constructed a PCH");
      const noPch=e=>{noBuild(e);assert.equal(e.profile?.pchCacheHit,undefined,"Unexpected PCH selection");};
      const cases=[
        ["cc:pch foreground miss",vec(2),"",output(7,noPch)],
        ["cc:pch prepare draft",vec(3),"",(_r,e)=>{
          assert.equal(e.precompiled,true,"Missing actual precompile acknowledgement");
          assert.equal(e.profile?.pchCacheHit,0);
          assert.ok(e.profile?.pchBytes>16);
          assert.ok(e.stages.some(s=>s.stage==="pch:build"));
          assert.equal(e.profile?.pchRejected,undefined,"Candidate PCH was rejected");
          assert.ok(!e.phases.some(p=>p.phase==="executing"||p.phase==="running"),"Draft precompile executed student code");
        },true],
        ["cc:pch exact draft run",vec(3),"",output(8,e=>{noBuild(e);assert.equal(e.profile?.programCacheHit,1);})],
        ["cc:pch edited source hit",vec(4),"",output(9,e=>{noBuild(e);assert.equal(e.profile?.pchCacheHit,1);assert.equal(e.profile?.pchRejected,undefined);})],
        ["cc:pch changed prefix",array,"",output(10,noPch)],
        ["cc:pch macros unchanged",macros,"",output(11,noPch)],
        ["cc:pch real diagnostics",vec(4).replace("std::cout<<","std::cout<<;"),"", (r,e)=>{
          noBuild(e);assert.equal(r.success,false);assert.ok(r.compile_error);assert.notEqual(r.exit_code,124);
          assert.equal(e.profile?.pchCacheHit,1);
          assert.equal(e.profile?.pchRejected,1,"PCH error path must retry normal compiler");
        }],
      ];
      for(const test of cases)schedule.push({test,repetition:1});
    }else if(ccFunction){
      const {buildFunctionProgram}=await loadHarness();
      for(const fixture of ccFunctions[language]){
        let previous;
        for(const [i,[input,expected]] of fixture.samples.entries()){
          const program=buildFunctionProgram(language,fixture.source,fixture.contract,input);
          if(i>0)assert.equal(program.code,previous,"Sample source must remain invariant");
          previous=program.code;
          schedule.push({test:["cc-function:"+fixture.name+":"+(i+1),program.code,program.stdin,r=>{assert.equal(r.success,true);assert.equal(r.exit_code,0);assert.equal(r.stdout.trim(),expected);}],repetition:i+1});
        }
      }
    }else if(ccWarm){
      const good=expected=>r=>{assert.equal(r.success,true);assert.equal(r.exit_code,0);assert.equal(r.stdout.trim(),expected);};
      const edited=language==="c"?code.replace("*p+1","*p+2"):code.replace("{x,42}","{x,43}");
      assert.notEqual(edited,code);
      const isolation=language==="c"?'#include <stdio.h>\nstatic int n; int main(){printf("%d",++n);}':'#include <iostream>\nstatic int n; int main(){std::cout<<++n;}';
      const cases=[
        ["cc:cold-session",code,stdin,good(expected)],
        ["cc:warm-changed-stdin",code,"99\n",good(language==="c"?"100":"99")],
        ["cc:warm-edited-source",edited,"41\n",good("43")],
        ["cc:warm-isolation-first",isolation,"",good("1")],
        ["cc:warm-isolation-repeat",isolation,"",good("1")],
        ["cc:warm-invalid-syntax",errors[language],"",r=>{assert.equal(r.success,false);assert.notEqual(r.exit_code,124);assert.ok(r.compile_error);assert.doesNotMatch(r.compile_error,/timed out|deadline exceeded|runtime unavailable/i);}],
        ["cc:warm-error-recovery",code,stdin,good(expected)],
        ["cc:warm-infinite loop",loops[language],"",r=>{assert.equal(r.success,false);assert.equal(r.exit_code,124);}],
        [expectCcSplit?"cc:warm-after-timeout":"cc:replacement-after-timeout",code,stdin,good(expected)],
        ["cc:warm-replacement",expectCcSplit?(language==="c"?code.replace("*p+1","*p+3"):code.replace("{x,42}","{x,44}")):edited,"41\n",good(expectCcSplit?"44":"43")]
      ];
      for(const test of cases)schedule.push({test,repetition:1});
      for(let i=1;i<=ccWarmSpeedSamples;i++){
        const delta=100+i,otherInput=1000+i;
        const source=language==="c"?code.replace("*p+1","*p+"+delta):code.replace("{x,42}","{x,"+delta+"}");
        const first=language==="c"?41+delta:delta,second=language==="c"?otherInput+delta:otherInput;
        for(const [kind,input,value] of [["compile","41\n",first],["cache",String(otherInput)+"\n",second]]){
          schedule.push({test:[CC_WARM_SPEED_PREFIX+kind+":"+i,source,input,(r,e)=>{
            good(String(value))(r);validateCcWarmSample({...e,result:r},kind);
          }],repetition:1});
        }
      }
    }else if(mode==="java-parity"){
      for(const c of parityCases)schedule.push({test:["parity:"+c.id,c.source,c.stdin,r=>{
        assert.equal(r.success,true);assert.equal(r.exit_code,0);
        assert.equal(r.class_cache_hit,0,"Distinct source must compile");
        assert.equal(r.stdout.replace(/\r\n/g,"\n"),c.expected,"Native Java output mismatch");
      }],repetition:1});
    }else if(mode==="java-dispatch"){
      for(const fixture of dispatchFixtures)schedule.push({test:[fixture.label,fixture.source,"",r=>{
        assert.equal(r.success,true);assert.equal(r.exit_code,0);
        assert.equal(r.class_cache_hit,0,"Dispatch fixture must compile distinct source");
        assert.equal(r.stdout.replace(/\r\n/g,"\n"),fixture.expected);
      }],repetition:1});
    }else if(mode==="java-security"){
      const good=(expected)=>r=>{assert.equal(r.success,true);assert.equal(r.exit_code,0);assert.equal(r.stdout.trim(),expected);};
      const tests=[
        ["security:managed heap exhaustion",'public class Main{public static void main(String[] args){byte[][] blocks=new byte[80][];try{for(int i=0;i<blocks.length;i++)blocks[i]=new byte[1024*1024];System.out.println("LIMIT NOT ENFORCED");}catch(OutOfMemoryError e){System.out.println("OOM");}}}',"",good("OOM")],
        ["security:heap recovery",'public class Main{public static void main(String[] args){System.out.println(42);}}',"",good("42")],
        ["security:output bound",'public class Main{public static void main(String[] args){for(int i=0;i<200;i++)System.out.println("x".repeat(1024));}}',"",r=>{assert.equal(r.success,false);assert.notEqual(r.exit_code,124);assert.match(r.stderr,/output.*(?:limit|exceed)/i);assert.ok(r.stdout.length+r.stderr.length<=65536);}],
        ["security:output recovery",'public class Main{public static void main(String[] args){System.out.println(43);}}',"",good("43")],
        ["security:execution timeout",loops.java,"",r=>{assert.equal(r.success,false);assert.equal(r.exit_code,124);}]
      ];
      for(const test of tests)schedule.push({test,repetition:1});
    }else if(mode==="java-stress"){
      // Ten deterministic cycles. Each includes cold/uncached work, cache hits,
      // failed compilation, recovery, isolated execution and verified timeout.
      const output=(expected,hit)=>r=>{assert.equal(r.success,true);assert.equal(r.exit_code,0);assert.equal(r.stdout.trim(),expected);assert.equal(r.class_cache_hit,hit);};
      for(let n=1;n<=10;n++){
        const prefix="stress-"+String(n).padStart(2,"0")+":";
        const cached='import java.util.*; public class Main{public static void main(String[] args){Scanner s=new Scanner(System.in);System.out.println(s.nextInt()+'+n+');}}';
        const iso='import java.nio.file.*; public class Main{static int x;public static void main(String[] args)throws Exception{Path p=Path.of("/tmp/bf-stress-'+n+'");System.out.println(++x+":"+Files.exists(p));Files.writeString(p,"private");}}';
        const recovery='public class Main{public static void main(String[] args){System.out.println('+n+'*13);}}';
        const afterTimeout='public class Main{public static void main(String[] args){System.out.println('+n+'*17);}}';
        const mixed=[
          [prefix+"compile miss",cached,"10\n",output(String(10+n),0)],
          [prefix+"cache hit",cached,"20\n",output(String(20+n),1)],
          [prefix+"cache hit changed stdin",cached,"-10\n",output(String(-10+n),1)],
          [prefix+"invalid syntax","public class Main { invalid"+n+" }","",r=>{assert.equal(r.success,false);assert.notEqual(r.exit_code,124);assert.ok(r.compile_error);assert.doesNotMatch(r.compile_error,/timed out|deadline exceeded|runtime unavailable/i);}],
          [prefix+"recover after compile error",recovery,"",output(String(n*13),0)],
          [prefix+"isolation miss",iso,"",output("1:false",0)],
          [prefix+"isolation hit",iso,"",output("1:false",1)],
          [prefix+"infinite loop","public class Main{public static void main(String[] args){int x="+n+";while(true){x++;}}}","",r=>{assert.equal(r.success,false);assert.equal(r.exit_code,124);}],
          [prefix+"recover after timeout",afterTimeout,"",output(String(n*17),0)],
          [prefix+"recovery cache hit",afterTimeout,"",output(String(n*17),1)]
        ];
        for(const test of mixed)schedule.push({test,repetition:n});
      }
    }else{
      if(mode!=="repeat") for(const test of cases) schedule.push({test,repetition:1});
      if(mode!=="correctness") for(let repetition=mode==="both"?2:1;repetition<=repetitions;repetition++) schedule.push({test:cases[0],repetition});
    }
    for(const {test:[label,source,input,check,precompile=false,trace=false],repetition} of schedule.filter(item=>(!selectedCase||item.test[0]===selectedCase)&&(!selectedCases.length||selectedCases.includes(item.test[0])))){
      let result, runEvidence;
      const startedAt=performance.now();
      try{
        // Exercise actual distinct source and stdin; comment-only changes cannot detect stale output.
        const varied=language==="java"&&label==="stdin and standard libraries"&&repetition>1;
        const variant=varied?source.replace("q.add(42)","q.add("+(repetition+100)+")"):source;
        const runInput=varied?String(repetition+99)+"\n":input;
        runEvidence=await run(language,variant,runInput,precompile,trace);
        result=runEvidence.result;
        if(runEvidence.error)throw Error(runEvidence.error);
        if(varied){assert.equal(result.success,true);assert.equal(result.stdout.trim(),String(repetition+100));}else check(result,runEvidence);
        if(primeJava&&label.endsWith(" ready"))assertPreparedRunEvidence(runEvidence);
        if(expectExecutionProfile){
          const p=runEvidence.executionProfile;
          if(result.success){
            assert.ok(p&&p.diagnosticOnly===true&&p.qualification===false&&p.scope==="guest-main"&&p.executionCompleted===true&&!p.profileError,"Missing actual guest method entry record");
            assert.equal(p.recordCap,8192);assert.ok(Number.isSafeInteger(p.recordedMethods)&&p.recordedMethods>0&&p.recordedMethods<=8192);
            assert.ok(Number.isSafeInteger(p.entrypointEntries)&&p.entrypointEntries>=1,"Actual Main.main entry was not observed");
            assert.ok(Number.isSafeInteger(p.interpreterEntries)&&p.interpreterEntries>0);
            assert.ok(Array.isArray(p.top)&&p.top.length>0&&p.top.length<=24);
            console.log("JAVA_GUEST_METHOD_COUNTS",JSON.stringify({label,record:p}));
          }else if(label==="prime:compile failure"||label==="prime:loop timeout"){
            assert.equal(p,null,"No completed invocation profile is possible for a compile failure or terminated guest");
          }
        }
        if(primeJava&&label==="prime:scanner first"){
          // Cold source may now overlap compiler work with an empty VM.
          // Accept either real path but do not count it as a warm speed sample.
          assert.ok([0,1].includes(runEvidence.profile?.guestVmPrepared),"Missing actual JVM path evidence");
          if(runEvidence.profile.guestVmPrepared===1)assertPreparedRunEvidence(runEvidence);
        }
        if(earlyJavaModules&&label==="prime:scanner first"){
          const p=runEvidence.profile;
          assert.ok(Number.isInteger(p?.earlyModuleCount)&&p.earlyModuleCount>0,"No verified early compiled modules");
          assert.ok(Number.isInteger(p?.earlyModulesBeforeAssets)&&p.earlyModulesBeforeAssets>=0&&p.earlyModulesBeforeAssets<=p.earlyModuleCount);
          assert.ok(Number.isFinite(p?.earlyModuleWaitMs)&&p.earlyModuleWaitMs>=0);
          if(!staticJava)assert.ok(p.compilerModuleHits>0,"Compile worker did not reuse immutable module");
          assert.ok(p.guestVmPrepared===1?p.guestVmModuleHits>0:p.executionModuleHits>0,"Execution worker did not reuse immutable module");
          console.log("JAVA_COLD_PROFILE",JSON.stringify({browserRunMs:runEvidence.browserRunMs,profile:p}));
        }
        if(earlyJavaModules&&label.endsWith(" ready")){
          assert.ok(runEvidence.profile?.guestVmModuleHits>0,"Prepared guest did not reuse compiled module");
        }
        if(primeJava&&label.startsWith("prime:immediate ")){
          assert.ok([0,1].includes(runEvidence.profile?.guestVmPrepared));
          if(runEvidence.profile.guestVmPrepared===1)assertPreparedRunEvidence(runEvidence);
        }
        if((primeJava&&label==="prime:loop timeout")||(pythonPrime&&label==="python:loop timeout"))assert.ok(runEvidence.phases.some(p=>p.phase==="running"||p.phase==="executing"),"Timeout before execution does not verify cancellation");
        if(ccFunction){assert.equal(runEvidence.profile?.programCacheHit,repetition===1?0:1,"Function cache miss/hit mismatch");if(repetition>1)assert.equal(runEvidence.profile?.browserccCompileAndLinkMs,undefined,"Cached program recompiled");}
        if(mode==="cc-warm"&&expectCcSplit){
          if(label==="cc:warm-infinite loop")assert.equal(result.cc_guest_timeout,true,"Expected isolated guest timeout");
          if(["cc:warm-changed-stdin","cc:warm-isolation-repeat","cc:warm-after-timeout"].includes(label))assert.equal(runEvidence.profile?.programCacheHit,1,"Expected cached program bytecode");
          if(label==="cc:warm-edited-source"||label==="cc:warm-replacement"){assert.equal(runEvidence.profile?.programCacheHit,0,"Edited source must compile");assert.ok(Number.isFinite(runEvidence.profile?.browserccCompileAndLinkMs),"Missing actual compiler timing");}
          if(result.success&&runEvidence.profile?.programCacheHit===1)assert.equal(runEvidence.profile?.browserccCompileAndLinkMs,undefined,"Cached program must bypass toolchain");
        }
        if(ccWarm&&label.startsWith("cc:warm-")&&result.success){
          assert.ok(Number.isFinite(runEvidence.profile?.runtimePreparationMs),"Missing runtime preparation timing");
          assert.ok(!runEvidence.stages.some(s=>/^(sysroot:fetch|(?:clang|lld)\.wasm:wasm-(?:compile|streaming))$/.test(s.stage)),"Unexpected runtime initialization in retained session");
        }
        if(staticJava&&language==="java"&&result.success&&result.class_cache_hit===0){
          assert.ok(Number.isFinite(runEvidence.profile?.staticCompileMs)&&runEvidence.profile.staticCompileMs>=0,"Missing static Java compiler timing on cache miss");
        }
        if(staticJava&&language==="java"&&result.class_cache_hit===1){
          assert.equal(runEvidence.profile?.staticCompileMs,undefined,"Cache hit must not invoke static Java compiler");
        }
        if(sharedJavaModules&&language==="java"&&result.success){
          assert.ok(Number.isInteger(runEvidence.profile?.executionModuleHits)&&runEvidence.profile.executionModuleHits>0,"Expected immutable module handoff into fresh execution worker");
        }
        if(expectMethodProfile&&language==="java"&&result.success){
          if(result.class_cache_hit===1)assert.equal(runEvidence.compilerProfile,null,"Cache hits must not claim compiler activity");
          else {
            const p=runEvidence.compilerProfile;
            assert.ok(p&&p.diagnosticOnly===true&&p.qualification===false&&!p.profileError,"Missing or failed compiler diagnostic");
            assert.ok(Number.isInteger(p.recordedMethods)&&p.recordedMethods>0&&p.recordedMethods<=8192);
            assert.equal(p.recordCap,8192);
            assert.equal(p.possiblyTruncated,p.recordedMethods>=8192);
            assert.ok(Number.isSafeInteger(p.interpreterEntries)&&p.interpreterEntries>0);
            assert.ok(Array.isArray(p.top)&&p.top.length>0&&p.top.length<=24);
          }
        }
        if(label==="infinite loop"||label.endsWith(":infinite loop")||label==="cc:warm-infinite loop"||label==="security:execution timeout") assert.ok(runEvidence.phases.some(p=>p.phase==="running"||p.phase==="executing"),"Timeout during preparation is not execution cancellation");
        if(splitJava&&language==="java"&&label==="static state and filesystem isolation"&&evidence.some(r=>r.language===language&&r.label===label&&r.pass)) {assert.equal(result.class_cache_hit,1,"Second isolation run must exercise cached classes in a fresh execution worker");assert.equal(runEvidence.profile?.compilerReused,0,"Cache hit must not invoke the compiler");}
        const durationMs=Math.round(performance.now()-startedAt);
        evidence.push({browser:browserName,language,label,repetition,pass:true,durationMs,browserRunMs:runEvidence.browserRunMs,precompiled:runEvidence.precompiled===true,result,profile:runEvidence.profile,compilerProfile:runEvidence.compilerProfile,executionProfile:runEvidence.executionProfile,progress:runEvidence.progress,phases:runEvidence.phases,stages:runEvidence.stages});
        console.log("PASS",language,label,`run ${repetition}/${repetitions}`,`${durationMs}ms`);
      } catch(error){
        failures++;
        const durationMs=Math.round(performance.now()-startedAt);
        evidence.push({browser:browserName,language,label,repetition,pass:false,durationMs,browserRunMs:runEvidence?.browserRunMs,error:String(error),result,profile:runEvidence?.profile,compilerProfile:runEvidence?.compilerProfile,executionProfile:runEvidence?.executionProfile,phases:runEvidence?.phases,progress:runEvidence?.progress,stages:runEvidence?.stages,lifecycle:runEvidence?.lifecycle??[...lifecycle]});
        console.error("FAIL",language,label,`run ${repetition}/${repetitions}`,`${durationMs}ms`,String(error),result?JSON.stringify(result):"");
      }
      saveReport();
      if(watchdogFailed)throw Error("Browser watchdog failure: report saved; aborting remaining certification cases");
      if(loopbackHarness&&runEvidence?.error==="runtime handshake deadline exceeded")throw Error("Local runtime handshake failed: report saved; aborting invalid test environment");
      if(pythonPrime&&result&&result.exit_code!==124&&label!=="python:recovery prepared")await new Promise(resolve=>setTimeout(resolve,pythonPrimePauseMs));
      if(primeJava&&result?.success&&!label.startsWith("prime:immediate ")&&!(primeImmediateSamples&&label===PRIME_SPEED_PREFIX+primeSpeedSamples+" ready"))await new Promise(resolve=>setTimeout(resolve,primePauseMs));
    }
  }
  if(!evidence.length)throw Error("No certification cases selected");
  if(mode==="java-parity"&&evidence.length!==parityCases.length)throw Error("Incomplete parity shard");
  if(mode==="java-stress"&&evidence.length!==100)throw Error("Incomplete stress suite");
  if(primeJava&&evidence.length!==9+primeSpeedSamples+primeImmediateSamples+Number(expectStringCoder)+referenceFixtures.length)throw Error("Incomplete pristine-VM schedule");
  if(pythonPrime&&evidence.length!==10+pythonWarmSamples+referenceFixtures.length)throw Error("Incomplete Python pristine-interpreter schedule");
  if(mode==="java-security"&&evidence.length!==5)throw Error("Incomplete resource-limit suite");
  if(mode==="java-dispatch"&&evidence.length!==dispatchFixtures.length)throw Error("Incomplete dispatch parity suite");
  if(ccPch&&evidence.length!==7)throw Error("Incomplete PCH qualification");
  if(mode==="cc-warm"&&evidence.length!==languages.length*(10+2*ccWarmSpeedSamples))throw Error("Incomplete C/C++ warm session suite");
  if(ccWarmSpeedSamples){
    const warm=summarizeCcWarmSpeed(evidence,languages,ccWarmSpeedSamples);
    console.log("CC_WARM_SPEED",JSON.stringify(warm));
    assert.ok(Object.values(warm).every(row=>row.compile.complete&&row.cache.complete),"Incomplete native speed qualification");
  }
  if(ccFunction&&evidence.length!==languages.reduce((n,l)=>n+functionLabels(l).length,0))throw Error("Incomplete C/C++ function suite");
  saveReport(true);
  if(pythonPrime){
    const speed=summarizePythonWarm(evidence,pythonWarmSamples);
    console.log("PYTHON_PRIME_SPEED",JSON.stringify(speed));
    assert.equal(speed.complete,true,"Missing qualifying prepared Python samples");
    if(process.env.BOUNTYFORGE_REQUIRE_PYTHON_SPEED_GATE==="true")assert.equal(speed.speedPass,true,"Python measured warm p95 failed target");
  }
  if(primeSpeedSamples){
    const speed=summarizePrimeSpeed(evidence,primeSpeedSamples,primeSpeedTargetMs);
    console.log("JAVA_PRIME_SPEED",JSON.stringify(speed));
    assert.equal(speed.complete,true,"Missing qualifying warm Java samples");
    if(strictPrimeSpeed)assert.equal(speed.speedPass,true,"Java measured warm p95 failed target");
  }
}finally{
  if(closeLoopbackParent)await closeLoopbackParent();
  if(watchdogFailed){
    let closeTimer;
    const closed=await Promise.race([
      browser.close().then(()=>true,()=>false),
      new Promise(resolve=>{closeTimer=setTimeout(()=>resolve(false),5000);})
    ]);
    clearTimeout(closeTimer);
    if(!closed){console.error("Browser close stalled after watchdog failure; exiting test process");process.exit(1);}
  }else await browser.close();
}
if(failures)process.exitCode=1;
