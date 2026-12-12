// Requires Playwright and a deployed runner with an allowlisted application origin.
import * as playwright from "playwright";
import {writeFileSync} from "node:fs";
import assert from "node:assert/strict";
const [app,host]=process.argv.slice(2).map(s=>new URL(s).origin);
const languages=(process.env.BOUNTYFORGE_LANGUAGES||"c,cpp,python,java").split(",").map(s=>s.trim()).filter(Boolean);
const engine=process.env.BOUNTYFORGE_BROWSER||"chromium";
if (!["chromium","firefox","webkit","msedge"].includes(engine)) throw Error("Unsupported browser");
const browser=await playwright[engine==="msedge"?"chromium":engine].launch({headless:true,...(engine==="msedge"?{channel:"msedge"}:{})});
const repetitions=Number(process.env.BOUNTYFORGE_REPETITIONS||"20");
if(!Number.isInteger(repetitions)||repetitions<1||repetitions>100) throw Error("Repetitions must be 1–100");
const evidence=[];
const page=await browser.newPage();
page.setDefaultTimeout(330000);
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
async function run(language,code,stdin,reuse=false) {
  return page.evaluate(({host,language,code,stdin,reuse})=>new Promise((resolve,reject)=>{
    const id=crypto.randomUUID(), protocol="bountyforge-v1";
    const pool=window.__bfSmokeFrames ||= new Map();
    const existing=reuse && pool.get(language);
    const frame=existing || document.createElement("iframe");
    let profile=null, metrics=null;
    frame.sandbox.add("allow-scripts","allow-same-origin");
    frame.hidden=true;
    if(!existing) frame.src=host+(language==="java"?"/ristretto/bountyforge/index.html":"/bountyforge/index.html");
    let sent=false;
    const cleanup=(keep=false)=>{clearTimeout(timer);removeEventListener("message",receive);if(!keep){frame.remove();pool.delete(language);}};
    const receive=e=>{
      if(e.source!==frame.contentWindow||e.origin!==host||e.data?.protocol!==protocol)return;
      if(e.data.type==="ready"&&!sent){sent=true;frame.contentWindow.postMessage({protocol,type:"run",id,language,code,stdin},host);}
      if(e.data.id!==id)return;
      if(e.data.type==="runtime-progress") console.log("PROGRESS",language,e.data.loaded,"/",e.data.total,e.data.cached?"cached":"network");
      if(e.data.type==="runtime-profile") profile=e.data.phases;
      if(e.data.type==="runtime-metrics") metrics=e.data;
      if(e.data.type==="result"){const keep=reuse && e.data.result.success; if(keep) pool.set(language,frame); cleanup(keep);resolve({...e.data.result,profile,metrics});}
      if(e.data.type==="unavailable"){cleanup();reject(Error("runtime unavailable"));}
    };
    const timer=setTimeout(()=>{cleanup();reject(Error("host deadline exceeded"));},315000);
    const hello=()=>frame.contentWindow?.postMessage({protocol,type:"hello"},host);
    addEventListener("message",receive);
    if(!existing){frame.addEventListener("load",hello,{once:true});document.body.append(frame);} else hello();
  }),{host,language,code,stdin,reuse});
}
try {
  await page.goto(app,{waitUntil:"domcontentloaded"});
  for(const [language,code,stdin,expected] of programs.filter(([language])=>languages.includes(language))){
    for(const [label,source,input,check] of [
      ["stdin and standard libraries",code,stdin,r=>{assert.equal(r.success,true);assert.equal(r.stdout.trim(),expected);}],
      ["empty input EOF",empty[language],"",r=>{assert.equal(r.success,true);assert.equal(r.stdout.trim(),"1");}],
      ["compile error",errors[language],"",r=>{assert.equal(r.success,false);assert.ok(r.compile_error);}],
      ["infinite loop",loops[language],"",r=>{assert.equal(r.success,false);assert.equal(r.exit_code,124);}]
    ]){
      let result;
      const startedAt=performance.now();
      try{
        result=await run(language,source,input);
        check(result);
        console.log("PASS",language,label,`${Math.round(performance.now()-startedAt)}ms`);
      } catch(error){
        failures++;
        console.error("FAIL",language,label,`${Math.round(performance.now()-startedAt)}ms`,String(error),result?JSON.stringify(result):"");
      }
    }
    for(let i=0;i<repetitions;i++){
      const started=performance.now();
      try {const r=await run(language,code,stdin,language==="c"||language==="cpp");assert.equal(r.success,true);assert.equal(r.stdout.trim(),expected);evidence.push({language,run:i+1,ok:true,ms:Math.round(performance.now()-started),profile:r.profile,metrics:r.metrics});}
      catch(error){failures++;evidence.push({language,run:i+1,ok:false,ms:Math.round(performance.now()-started),error:String(error)});}
      console.log(JSON.stringify(evidence.at(-1)));
    }
    await page.evaluate(()=>{for(const frame of window.__bfSmokeFrames?.values()||[])frame.remove();window.__bfSmokeFrames?.clear();});
  }
}finally{await browser.close();
  const summary=languages.map(language=>{const rows=evidence.filter(r=>r.language===language);const warm=rows.filter(r=>r.ok&&r.run>1).map(r=>r.ms).sort((a,b)=>a-b);const q=p=>warm.length?warm[Math.ceil(p*warm.length)-1]:null;return {language,attempted:rows.length,passed:rows.filter(r=>r.ok).length,firstRun:rows[0]||null,warmP50Ms:q(.5),warmP95Ms:q(.95)};});
  writeFileSync(process.env.BOUNTYFORGE_REPORT||`bountyforge-${engine}-report.json`,JSON.stringify({engine,app,host,failures,summary,evidence},null,2));
}
if(failures)process.exitCode=1;
