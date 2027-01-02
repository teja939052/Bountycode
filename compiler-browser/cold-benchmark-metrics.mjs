// Fresh-browser performance evidence: one independently verified first run per
// spawned smoke process. Never combine incomplete or mixed-inventory samples.
const finite=value=>typeof value==="number"&&Number.isFinite(value)&&value>=0;
const allowed=new Set(["c","cpp","python","java"]);
const sha=/^[a-f0-9]{64}$/;
export function extractColdSample(report,{language,inventorySha256,app,host,expectedStaticJava=false,expectCcSplit=true}){
  if(!allowed.has(language)||!sha.test(inventorySha256)||report?.inventorySha256!==inventorySha256||
    report.app!==app||report.host!==host||report.browser!=="chromium"||report.mode!=="correctness"||
    report.diagnosticOnly===true||report.qualification===false||report.expectMethodProfile===true||report.complete!==true||report.repetitions!==1||report.languages?.length!==1||report.languages[0]!==language||
    report.loopbackHarness!==true||report.evidence?.length!==1||
    Boolean(report.staticJava)!==expectedStaticJava||Boolean(report.expectCcSplit)!==expectCcSplit){
    throw Error("Incomplete or mismatched first-run report");
  }
  const row=report.evidence[0];
  if(row.language!==language||row.label!=="stdin and standard libraries"||row.repetition!==1||
     row.compilerProfile!=null||row.executionProfile!=null||row.pass!==true||row.precompiled===true||row.result?.success!==true||row.result.exit_code!==0||
     row.result.stdout?.trim()!=="42"||!finite(row.browserRunMs)||!finite(row.durationMs)){
    throw Error("First-run fixture failed or missing actual browser timing");
  }
  if(language==="java"){
    if(report.splitJava!==true||row.result.class_cache_hit!==0)throw Error("Cold Java sample did not compile fresh source in split runtime");
    if(expectedStaticJava&&(!finite(row.profile?.staticCompileMs)||![0,1].includes(row.profile?.staticCompileBeforeRuntime)))
      throw Error("Cold Java AOT sample is missing actual compile-worker timings");
  }
  if((language==="c"||language==="cpp")&&expectCcSplit&&row.profile?.programCacheHit!==0)throw Error("Cold native sample did not compile fresh source");
  if(row.profile?.guestVmPrepared===1)throw Error("Cold no-prewarm sample selected a previously prepared JVM");
  const handshake=row.phases?.find(p=>p.phase==="handshake")?.ms;
  if(!finite(handshake))throw Error("Missing runtime frame handshake timing");
  return {browserRunMs:row.browserRunMs,frameAndRunMs:row.durationMs,handshakeMs:handshake,profile:row.profile??null};
}
export function summarizeColdSamples(records,count,targetMs=1000){
  if(!Number.isInteger(count)||count<20||count>100||!finite(targetMs)||targetMs<=0)throw Error("Invalid cold sample gate");
  const unique=new Set(),times=[],frameTimes=[];
  for(const row of records){
    if(!Number.isInteger(row?.sample)||row.sample<1||row.sample>count||unique.has(row.sample))continue;
    unique.add(row.sample);
    if(row.pass!==true||!finite(row.browserRunMs)||!finite(row.frameAndRunMs))continue;
    times.push(row.browserRunMs);frameTimes.push(row.frameAndRunMs);
  }
  const complete=records.length===count&&unique.size===count&&times.length===count;
  times.sort((a,b)=>a-b);frameTimes.sort((a,b)=>a-b);
  const q=(p,values=times)=>complete?values[Math.ceil(p*count)-1]:null;
  return {scheduled:count,attempted:records.length,qualified:times.length,complete,
    metric:"fresh-browser-message-run-to-result-ms",p50Ms:q(.5),p95Ms:q(.95),maxMs:complete?times.at(-1):null,
    frameAndRunP50Ms:q(.5,frameTimes),frameAndRunP95Ms:q(.95,frameTimes),
    targetMs,speedPass:complete&&q(.95)<targetMs};
}
