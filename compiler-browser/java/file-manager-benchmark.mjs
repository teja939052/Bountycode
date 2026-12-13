// Native interpreted-javac comparison. Not a Ristretto/WASM benchmark.
import {execFileSync} from "node:child_process";
import {readFileSync,writeFileSync,mkdirSync,mkdtempSync,rmSync} from "node:fs";
import {join,resolve} from "node:path";
import {tmpdir} from "node:os";
import assert from "node:assert/strict";
import {patchJavaFileManager} from "./file-manager-patch.mjs";
const [upstream,output]=process.argv.slice(2);
if(!upstream||!output)throw Error("Usage: node file-manager-benchmark.mjs PINNED_RISTRETTO REPORT.json");
const pin="bbdaa31e1c0761cb10c019d67e80d3484429f4e0";
assert.equal(execFileSync("git",["rev-parse","HEAD"],{cwd:upstream,encoding:"utf8"}).trim(),pin);
const java=process.env.BOUNTYFORGE_BRIDGE_JAVA||"java",javac=process.env.BOUNTYFORGE_BRIDGE_JAVAC||"javac";
const version=execFileSync(java,["--version"],{encoding:"utf8"}).trim();
assert.match(version,/^(openjdk|java) 21([.\s]|$)/);
assert.match(execFileSync(javac,["-version"],{encoding:"utf8"}),/^javac 21([.\s]|$)/);
const original=execFileSync("git",["show",pin+":ristretto_javac/src/bridge/java/org/ristretto/compiler/CompilerBridge.java"],{cwd:upstream,encoding:"utf8"});
const driver='import org.ristretto.compiler.CompilerBridge;\nimport java.security.MessageDigest;\nimport java.util.HexFormat;\npublic class Bench {\n public static void main(String[] args) throws Exception {\n  var hash = MessageDigest.getInstance("SHA-256");\n  for(int i=0;i<12;i++) {\n   String source="import java.util.*; public class Main { public static void main(String[] a){ var q=new PriorityQueue<Integer>(); q.add("+(i+1)+");q.add(42);System.out.println(q.poll());} }";\n   long t=System.nanoTime(); Object[] r=CompilerBridge.compile(new String[]{"Main"},new String[]{source},new String[]{"-proc:none","-g"}); long ms=(System.nanoTime()-t)/1000000;\n   if(!r[0].equals(0)||r.length!=3)throw new AssertionError("compile failed "+i);\n   System.out.println(i+","+ms+","+HexFormat.of().formatHex(hash.digest((byte[])r[2])));\n  }\n }\n}\n';
const root=mkdtempSync(join(tmpdir(),"bf-interpreted-ab-"));
try{
 const order=["baseline","candidate","candidate","baseline"], rounds=[];
 for(const [mode,source] of [["baseline",original],["candidate",patchJavaFileManager(original)]]){
   const dir=join(root,mode);mkdirSync(dir);
   writeFileSync(join(dir,"CompilerBridge.java"),source);
   writeFileSync(join(dir,"Bench.java"),driver);
   execFileSync(javac,["--release","8","-d",dir,join(dir,"CompilerBridge.java")],{timeout:30000});
   execFileSync(javac,["--release","21","-cp",dir,"-d",dir,join(dir,"Bench.java")],{timeout:30000});
 }
 for(const mode of order){
   const raw=execFileSync(java,["-Xint","-Xmx512m","-cp",join(root,mode),"Bench"],{cwd:root,timeout:120000,encoding:"utf8"});
   const cases=raw.trim().split("\n").map((line,i)=>{
     const [index,ms,sha256]=line.split(",");
     assert.equal(Number(index),i);assert.ok(Number.isFinite(Number(ms))&&Number(ms)>=0);assert.match(sha256,/^[a-f0-9]{64}$/);
     return {index:i,ms:Number(ms),sha256};
   });
   assert.equal(cases.length,12);
   if(rounds.length)assert.deepEqual(cases.map(c=>c.sha256),rounds[0].cases.map(c=>c.sha256));
   rounds.push({mode,cases});
 }
 const summary={};
 for(const mode of ["baseline","candidate"]){
   const samples=rounds.filter(r=>r.mode===mode);
   const warm=samples.flatMap(r=>r.cases.slice(1).map(c=>c.ms)).sort((a,b)=>a-b);
   summary[mode]={coldMs:samples.map(r=>r.cases[0].ms),warmSamples:warm.length,warmP50Ms:(warm[10]+warm[11])/2,warmP95Ms:warm[Math.ceil(.95*warm.length)-1]};
 }
 writeFileSync(resolve(output),JSON.stringify({scope:"native-hotspot-Xint-only",qualification:false,pin,version,order,rounds,summary},null,2));
 console.log(summary);
}finally{rmSync(root,{recursive:true,force:true});}
