// Run against the pinned, unmodified upstream Java source. Native verification
// is a correctness probe, not evidence of a browser speedup.
import {readFileSync,writeFileSync,mkdtempSync,rmSync,mkdirSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {tmpdir} from "node:os";
import {join,resolve} from "node:path";
import assert from "node:assert/strict";
import {patchJavaFileManager} from "./file-manager-patch.mjs";
const upstream=process.argv[2];
if(!upstream)throw Error("Usage: node file-manager-probe.mjs /path/to/clean/ristretto");
const original=readFileSync(resolve(upstream,"ristretto_javac/src/bridge/java/org/ristretto/compiler/CompilerBridge.java"),"utf8").replace(/\r\n/g,"\n");
const modified=patchJavaFileManager(original);
assert.throws(()=>patchJavaFileManager(modified));
const root=mkdtempSync(join(tmpdir(),"bountyforge-file-manager-"));
const driver=`import java.util.*;
import org.ristretto.compiler.CompilerBridge;
public class Probe {
  static final String[] OPT={"-proc:none","-g"};
  static Object[] compile(String source,String[] opts){
    return CompilerBridge.compile(new String[]{"Main"},new String[]{source},opts);
  }
  static void check(boolean ok,String msg){if(!ok)throw new AssertionError(msg);}
  static String signature(Object[] result){
    StringBuilder out=new StringBuilder();
    out.append(result[0]);
    if(((Integer)result[0])==0)
      for(int i=1;i<result.length;i+=2)out.append("|").append(result[i]).append(":").append(Base64.getEncoder().encodeToString((byte[])result[i+1]));
    return out.toString();
  }
  public static void main(String[] args){
    for(int i=0;i<25;i++){
      Object[] result=compile("import java.util.*; public class Main { public static void main(String[] args){PriorityQueue<Integer> q=new PriorityQueue<>();q.add("+i+");System.out.println(q.poll());} }",OPT);
      check(((Integer)result[0])==0,"valid "+i);
      System.out.println(signature(result));
    }
    Object[] withNested=compile("public class Main {static class Old{}}",OPT);
    check(((Integer)withNested[0])==0 && withNested.length==5,"nested class");
    System.out.println(signature(withNested));
    Object[] withoutNested=compile("public class Main {}",OPT);
    check(((Integer)withoutNested[0])==0 && withoutNested.length==3,"stale nested class");
    System.out.println(signature(withoutNested));
    Object[] invalid=compile("public class Main { invalid }",OPT);
    check(((Integer)invalid[0])!=0,"invalid accepted");
    System.out.println(signature(invalid));
    Object[] recovered=compile("public class Main { static int x=42; }",OPT);
    check(((Integer)recovered[0])==0,"recovery");
    System.out.println(signature(recovered));
    Object[] changed=compile("public class Main {}",new String[]{"-proc:none","-g:none"});
    check(((Integer)changed[0])==0,"changed options");
    System.out.println(signature(changed));
    Object[] restored=compile("public class Main {}",OPT);
    check(((Integer)restored[0])==0,"restore options");
    System.out.println(signature(restored));
  }
}`;
try{
  function run(mode,source){
    const dir=join(root,mode);mkdirSync(dir);
    const bridge=join(dir,"CompilerBridge.java");writeFileSync(bridge,source);
    const probe=join(dir,"Probe.java");writeFileSync(probe,driver);
    const javac=process.env.BOUNTYFORGE_BRIDGE_JAVAC||"javac";
    const java=process.env.BOUNTYFORGE_BRIDGE_JAVA||"java";
    execFileSync(javac,["--release","8","-d",dir,bridge],{stdio:"pipe",timeout:30000});
    execFileSync(javac,["--release","21","-cp",dir,"-d",dir,probe],{stdio:"pipe",timeout:30000});
    return execFileSync(java,["-cp",dir,"Probe"],{cwd:dir,encoding:"utf8",timeout:120000,stdio:["ignore","pipe","pipe"]}).trim().split("\n");
  }
  const a=run("baseline",original),b=run("candidate",modified);
  assert.equal(a.length,31);
  assert.deepEqual(b,a,"candidate class bytes/status differ from baseline");
  console.log("PASS: 31 native compiler requests; exact class bytes/status parity, recycle boundary, invalid-source recovery and option changes");
}finally{rmSync(root,{recursive:true,force:true});}
