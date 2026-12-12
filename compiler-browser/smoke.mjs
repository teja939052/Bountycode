// Requires Playwright and a deployed runner with an allowlisted application origin.
import { chromium, firefox, webkit } from "playwright";
import assert from "node:assert/strict";
const [app,host]=process.argv.slice(2).map(s=>new URL(s).origin);
const languages=(process.env.BOUNTYFORGE_LANGUAGES||"c,cpp,python,java").split(",").map(s=>s.trim()).filter(Boolean);
const repetitions=Math.min(100,Math.max(1,Number(process.env.BOUNTYFORGE_REPETITIONS||20)));
const browserName=(process.env.BOUNTYFORGE_BROWSER||"chromium").toLowerCase();
const browserType={chromium,chrome:chromium,firefox,webkit,msedge:chromium}[browserName];
if(!browserType) throw new Error(`Unsupported BOUNTYFORGE_BROWSER: ${browserName}`);
const launchOptions={headless:true,args:process.env.BROWSER_IGNORE_CERT_ERRORS==="true"?["--ignore-certificate-errors"]:[]};
if(process.env.BOUNTYFORGE_EXECUTABLE_PATH) launchOptions.executablePath=process.env.BOUNTYFORGE_EXECUTABLE_PATH;
if(browserName==="msedge") launchOptions.channel="msedge";
const browser=await browserType.launch(launchOptions);
const page=await browser.newPage();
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
async function run(language,code,stdin) {
  return page.evaluate(({host,language,code,stdin})=>new Promise((resolve,reject)=>{
    const id=crypto.randomUUID(), protocol="bountyforge-v1";
    const frame=document.createElement("iframe");
    frame.sandbox.add("allow-scripts","allow-same-origin");
    frame.hidden=true;
    frame.src=host+(language==="java"?"/ristretto/bountyforge/index.html":"/bountyforge/index.html");
    let sent=false;
    let profile=null;
    let progress=[];
    const cleanup=()=>{clearTimeout(timer);removeEventListener("message",receive);frame.remove();};
    const sendHello=()=>frame.contentWindow?.postMessage({protocol,type:"hello"},host);
    const receive=e=>{
      if(e.source!==frame.contentWindow||e.origin!==host||e.data?.protocol!==protocol)return;
      if(e.data.type==="ready"&&!sent){sent=true;frame.contentWindow.postMessage({protocol,type:"run",id,language,code,stdin},host);}
      if(e.data.id!==id)return;
      if(e.data.type==="runtime-progress") { progress.push({loaded:e.data.loaded,total:e.data.total,cached:Boolean(e.data.cached)}); console.log("PROGRESS",language,e.data.loaded,"/",e.data.total,e.data.cached?"cached":"network"); }
      if(e.data.type==="runtime-profile") profile=e.data.phases||null;
      if(e.data.type==="result"){cleanup();resolve({result:e.data.result,profile,progress});}
      if(e.data.type==="unavailable"){cleanup();reject(Error("runtime unavailable"));}
    };
    const timer=setTimeout(()=>{cleanup();reject(Error("host deadline exceeded"));},240000);
    addEventListener("message",receive); frame.addEventListener("load",sendHello,{once:true}); document.body.append(frame);
  }),{host,language,code,stdin});
}
try {
  await page.goto(app,{waitUntil:"domcontentloaded"});
  const evidence=[];
  for(const [language,code,stdin,expected] of programs.filter(([language])=>languages.includes(language))){
    for(let repetition=1; repetition<=repetitions; repetition++) for(const [label,source,input,check] of [
      ["stdin and standard libraries",code,stdin,r=>{assert.equal(r.success,true);assert.equal(r.stdout.trim(),expected);}],
      ["empty input EOF",empty[language],"",r=>{assert.equal(r.success,true);assert.equal(r.stdout.trim(),"1");}],
      ["compile error",errors[language],"",r=>{assert.equal(r.success,false);assert.ok(r.compile_error);}],
      ["infinite loop",loops[language],"",r=>{assert.equal(r.success,false);assert.equal(r.exit_code,124);}]
    ]){
      let result;
      const startedAt=performance.now();
      try{
        const runEvidence=await run(language,source,input);
        result=runEvidence.result;
        check(result);
        const durationMs=Math.round(performance.now()-startedAt);
        evidence.push({browser:browserName,language,label,repetition,pass:true,durationMs,result,profile:runEvidence.profile,progress:runEvidence.progress});
        console.log("PASS",language,label,`run ${repetition}/${repetitions}`,`${durationMs}ms`);
      } catch(error){
        failures++;
        const durationMs=Math.round(performance.now()-startedAt);
        evidence.push({browser:browserName,language,label,repetition,pass:false,durationMs,error:String(error),result});
        console.error("FAIL",language,label,`run ${repetition}/${repetitions}`,`${durationMs}ms`,String(error),result?JSON.stringify(result):"");
      }
    }
  }
  if(process.env.BOUNTYFORGE_REPORT) {
    const {writeFileSync}=await import("node:fs");
    writeFileSync(process.env.BOUNTYFORGE_REPORT,JSON.stringify({app,host,browser:browserName,repetitions,languages,evidence},null,2));
  }
}finally{await browser.close();}
if(failures)process.exitCode=1;
