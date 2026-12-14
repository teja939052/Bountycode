// Produce native reference outputs. No expected values originate from the browser.
import {execFileSync} from "node:child_process";
import {mkdtempSync,mkdirSync,writeFileSync,rmSync,renameSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,resolve} from "node:path";
import assert from "node:assert/strict";
import {javaParityFixtures,validateOracle} from "./java-parity-fixtures.mjs";
const output=resolve(process.argv[2]||"java21-native-oracle.json");
const java=process.env.BOUNTYFORGE_BRIDGE_JAVA||"java";
const javac=process.env.BOUNTYFORGE_BRIDGE_JAVAC||"javac";
const javaVersion=execFileSync(java,["--version"],{encoding:"utf8"}).trim();
const javacVersion=execFileSync(javac,["-version"],{encoding:"utf8"}).trim();
assert.match(javaVersion,/^(openjdk|java) 21([.\s]|$)/);
assert.match(javacVersion,/^javac 21([.\s]|$)/);
const cases=javaParityFixtures();
assert.equal(cases.length,250);
assert.equal(new Set(cases.map(c=>c.id)).size,250);
assert.equal(new Set(cases.map(c=>c.source)).size,250);
const root=mkdtempSync(join(tmpdir(),"bf-java21-"));
// Each source has its own class output directory. Fresh native process per run.
const driver='import javax.tools.*; import java.nio.file.*; public class OracleCompiler { public static void main(String[] a)throws Exception { JavaCompiler c=ToolProvider.getSystemJavaCompiler(); for(String d:a){try(StandardJavaFileManager fm=c.getStandardFileManager(null,null,null)){var p=Path.of(d);var units=fm.getJavaFileObjects(p.resolve("Main.java").toFile());if(!c.getTask(null,fm,null,java.util.List.of("--release","21","-proc:none","-g","-d",d),null,units).call())throw new IllegalStateException(d);}}}}';
try{
 const driverPath=join(root,"OracleCompiler.java");writeFileSync(driverPath,driver);
 execFileSync(javac,["--release","21","-d",root,driverPath],{timeout:30000});
 const dirs=cases.map(c=>{const d=join(root,c.id);mkdirSync(d);writeFileSync(join(d,"Main.java"),c.source);return d;});
 // Chunk command-line args to keep Windows command-line lengths bounded.
 for(let i=0;i<dirs.length;i+=20)execFileSync(java,["-cp",root,"OracleCompiler",...dirs.slice(i,i+20)],{cwd:root,timeout:120000,stdio:"pipe"});
 const evidence=[];
 for(let i=0;i<cases.length;i++){
  const c=cases[i];
  const stdout=execFileSync(java,["-Dfile.encoding=UTF-8","-cp",dirs[i],"Main"],{cwd:dirs[i],input:c.stdin,encoding:"utf8",timeout:15000,maxBuffer:65536});
  evidence.push({id:c.id,sha256:c.sha256,stdout:stdout.replace(/\r\n/g,"\n")});
 }
 const oracle={schema:1,javaVersion,javacVersion,complete:true,evidence};
 validateOracle(oracle);
 writeFileSync(output+".tmp",JSON.stringify(oracle,null,2));renameSync(output+".tmp",output);
 console.log("PASS "+evidence.length+" native Java 21 fixtures: "+output);
}finally{rmSync(root,{recursive:true,force:true});}
