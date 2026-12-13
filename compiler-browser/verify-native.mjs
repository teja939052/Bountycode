// Native references verify generated harness source, not WASM runtime behavior.
import {execFileSync} from "node:child_process";
import {mkdtempSync,writeFileSync,rmSync,existsSync} from "node:fs";
import {tmpdir} from "node:os";
import {join,resolve,dirname} from "node:path";
import {fileURLToPath,pathToFileURL} from "node:url";
import assert from "node:assert/strict";
const root=resolve(dirname(fileURLToPath(import.meta.url)),"..");
const temp=mkdtempSync(join(tmpdir(),"bountyforge-native-"));
const localTsc=join(root,"frontend/node_modules/.bin/tsc");
const run=(cmd,args,input="")=>execFileSync(cmd,args,{cwd:temp,input,encoding:"utf8",timeout:15000});
try{
  run(existsSync(localTsc)?localTsc:"tsc",[join(root,"frontend/src/services/browserFunctionHarness.ts"),"--target","ES2022","--module","ES2022","--strict","--skipLibCheck","--outDir",temp]);
  writeFileSync(join(temp,"package.json"),'{"type":"module"}');
  const {buildFunctionProgram,parseFunctionContract,functionOutputMatches}=await import(pathToFileURL(join(temp,"browserFunctionHarness.js")).href);
  const sig={name:"sum",parameters:["int[]"],returns:"int"};
  const samples={
    c:"int sum(int*a,int n){int s=0;for(int i=0;i<n;i++)s+=a[i];return s;}",
    cpp:"int sum(std::vector<int> a){int s=0;for(int v:a)s+=v;return s;}",
    java:"public class Solution {int sum(int[] a){int s=0;for(int v:a)s+=v;return s;}}",
    python:"def sum(a):\n    return __builtins__.sum(a)"
  };
  for(const [lang,source] of Object.entries(samples)){
    for(const [input,expected] of [["[[10,20,12]]","42"],["[[]]","0"],["[[-5,3]]","-2"]]){
      const program=buildFunctionProgram(lang,source,sig,input);
      let output;
      if(lang==="c"){writeFileSync(join(temp,"main.c"),program.code);run("gcc",["-std=c17","main.c","-o","c"]);output=run(join(temp,"c"),[],program.stdin);}
      if(lang==="cpp"){writeFileSync(join(temp,"main.cpp"),program.code);run("g++",["-std=c++17","main.cpp","-o","cpp"]);output=run(join(temp,"cpp"),[],program.stdin);}
      if(lang==="java"){writeFileSync(join(temp,"Main.java"),program.code);run("javac",["Main.java"]);output=run("java",["-cp",temp,"Main"],program.stdin);}
      if(lang==="python"){writeFileSync(join(temp,"main.py"),program.code);output=run("python3",["main.py"],program.stdin);}
      assert.equal(functionOutputMatches(output,expected,sig),true,lang+" "+input+" output "+output);
      console.log("PASS",lang,input,expected);
    }
  }
  // Compile each effective Java source only once; different cases must
  // produce the same source and fresh native processes must give exact output.
  const javaGroups=[
    [samples.java,sig,[["[[10,20,12]]","42"],["[[]]","0"],["[[-5,3]]","-2"],["[[-2147483648]]","-2147483648"]]],
    ["public class Solution {static int[] mix(int x,boolean b,int[] a,int[] c){return new int[]{x,b?1:0,a.length,c.length};}}",
      {name:"mix",parameters:["int","bool","int[]","int[]"],returns:"int[]",receiver:"static"},
      [["[-2147483648,true,[1,2],[]]","[-2147483648,1,2,0]"],["[2147483647,false,[],[-3]]","[2147483647,0,0,1]"]]],
    ["class Solution {boolean ready(){return true;}}",{name:"ready",parameters:[],returns:"bool"},[["[]","true"]]]
  ];
  for(const [source,contract,cases] of javaGroups){
    const baseline=buildFunctionProgram("java",source,contract,cases[0][0]);
    writeFileSync(join(temp,"Main.java"),baseline.code);
    run("javac",["--release","21","Main.java"]);
    for(const [input,expected] of cases){
      const program=buildFunctionProgram("java",source,contract,input);
      assert.equal(program.code,baseline.code,"Java source must be independent of sample input");
      const output=run("java",["-cp",temp,"Main"],program.stdin);
      assert.equal(functionOutputMatches(output,expected,contract),true,output);
      console.log("PASS java compile-once",input,expected);
    }
  }
  assert.equal(parseFunctionContract({...sig,name:"x();bad"}),null);
  assert.throws(()=>buildFunctionProgram("c",samples.c,sig,'[["not an int"]]'));
  assert.equal(functionOutputMatches("debug\n42","42",sig),false);
  console.log("PASS invalid contract/input and strict output comparison");
}finally{rmSync(temp,{recursive:true,force:true});}
