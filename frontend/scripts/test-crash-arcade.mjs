import { readFileSync } from "node:fs";
const html = readFileSync(new URL("../public/crash/index.html", import.meta.url), "utf8");
const code = html.match(/<script>([\s\S]*?)<\/script>/)?.[1];
if (!code) throw new Error("Missing standalone game script");
function verify(code, URLClass){
 const assert=(condition,message)=>{if(!condition)throw Error(message)};
 const elements=new Map(), handlers=new Map(), docHandlers=new Map(), frames=new Map(), local=new Map(), session=new Map([['bc.crash.return','/prepare?area=journey'],['bc.crash.ref','test-123']]);let id=0;
 const ctx=new Proxy({createLinearGradient:()=>({addColorStop(){}})},{get:(o,k)=>k in o?o[k]:()=>{}});
 const element=name=>{if(!elements.has(name))elements.set(name,{textContent:"",href:"/",getContext:()=>ctx,focus(){},addEventListener(){},setAttribute(){}});return elements.get(name)};
 const storage=m=>({getItem:k=>m.get(k)||null,setItem:(k,v)=>m.set(k,v)});
 const document={getElementById:element,querySelectorAll:()=>[],addEventListener:(k,v)=>docHandlers.set(k,v),hidden:false};
 const window={addEventListener:(k,v)=>handlers.set(k,v)};
 const fixedMath=Object.create(Math);fixedMath.random=()=>.5;
 new Function("document","window","location","sessionStorage","localStorage","matchMedia","requestAnimationFrame","cancelAnimationFrame","Math","URL",code)(document,window,{origin:"https://example.test"},storage(session),storage(local),()=>({matches:true}),fn=>{frames.set(++id,fn);return id},n=>frames.delete(n),fixedMath,URLClass);
 assert(element("retry").href==="https://example.test/prepare?area=journey","safe retry route");
 assert(element("reference").textContent==="Error reference: test-123","error ref");
 assert(element("score").textContent===0,"initial score");
 element("play").onclick();assert(frames.size===1,"start schedules one frame");
 let t=100;for(let i=0;i<320;i++){const next=[...frames.entries()][0];assert(next,"flight stopped unexpectedly");frames.delete(next[0]);next[1](t);t+=16.67}
 assert(Number(element("score").textContent)>0,"coin collection");assert(Number(local.get("bc.byte-rescue.best"))>0,"local high score");
 element("play").onclick();assert(frames.size===0,"pause stops frame");element("play").onclick();assert(frames.size===1,"resume one frame");
 document.hidden=true;docHandlers.get("visibilitychange")();assert(frames.size===0,"hidden pause");
 element("restart").onclick();assert(element("score").textContent===0&&frames.size===1,"restart resets and starts once");
 return "PASS: initial render, return route, reference, start, 320 simulated frames, coin collection, score persistence, pause/resume, hidden pause, restart";
}
console.log(verify(code, URL));
