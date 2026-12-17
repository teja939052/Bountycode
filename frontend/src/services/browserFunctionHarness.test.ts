import { describe,it,expect } from "vitest";
import { buildFunctionProgram, parseFunctionContract, parseArguments, functionOutputMatches, supportsFunctionContract } from "./browserFunctionHarness";
import type { FunctionContract } from "./browserFunctionHarness";
const sum:FunctionContract={name:"sum",parameters:["int[]"],returns:"int"};
describe("public function practice harness",()=>{
  it("validates metadata and JSON, never interpolating arbitrary input",()=>{
    expect(parseFunctionContract({...sum,name:"x();evil"})).toBeNull();
    expect(()=>parseArguments("[[1,\"bad\"]]",sum)).toThrow();
    expect(()=>parseArguments("[[2147483648]]",sum)).toThrow();
    expect(parseArguments("[[1,2]]",sum)).toEqual([[1,2]]);
  });
  it("builds C pointer/length, C++ vector, Java array and Python JSON calls",()=>{
    expect(buildFunctionProgram("c","int sum(int*a,int n){return n;}",sum,"[[1,2]]").code).toContain("sum(__bf_arg_0,__bf_arg_0_length)");
    expect(buildFunctionProgram("cpp","int sum(std::vector<int> a){return a.size();}",sum,"[[1,2]]").code).toContain("sum(__bf_arg_0)");
    expect(buildFunctionProgram("java","public class Solution {int sum(int[] a){return a.length;}}",sum,"[[1,2]]").code).toContain("new Solution().sum(__bf_arg_0)");
    expect(buildFunctionProgram("python","def sum(a): return len(a)",sum,"[[1,2]]").stdin).toBe("[[1,2]]");
  });
  it("generates identical C/C++ source for changed sample values",()=>{
    const contract:FunctionContract={name:"mix",parameters:["int","bool","int[]","int[]"],returns:"int",receiver:"free"};
    for(const [lang,source] of [["c","int mix(int x,bool b,int*a,int n,int*c,int m){return x;}"],["cpp","int mix(int x,bool b,std::vector<int>a,std::vector<int>c){return x;}"]] as const){
      const first=buildFunctionProgram(lang,source,contract,"[-2147483648,true,[1,2],[]]");
      const second=buildFunctionProgram(lang,source,contract,"[2147483647,false,[],[-3]]");
      expect(first.code).toBe(second.code);
      expect(first.stdin).toBe("-2147483648\n1\n2\n1\n2\n0\n");
      expect(second.stdin).toBe("2147483647\n0\n0\n1\n-3\n");
      expect(first.code).not.toContain("2147483648");
      expect(()=>buildFunctionProgram(lang,source,contract,'[0,true,["bad"],[]]')).toThrow();
    }
  });
  it("generates identical Java source for different validated arguments",()=>{
    const contract:FunctionContract={name:"mix",parameters:["int","bool","int[]","int[]"],returns:"int[]",receiver:"static"};
    const solution="public class Solution {static int[] mix(int x,boolean b,int[] a,int[] c){return a;}}";
    const first=buildFunctionProgram("java",solution,contract,"[-2147483648,true,[1,2],[]]");
    const second=buildFunctionProgram("java",solution,contract,"[2147483647,false,[],[-3]]");
    expect(first.code).toBe(second.code);
    expect(first.stdin).toBe("-2147483648\ntrue\n2\n1\n2\n0\n");
    expect(second.stdin).toBe("2147483647\nfalse\n0\n1\n-3\n");
    expect(first.code).toContain("Solution.mix(__bf_arg_0,__bf_arg_1,__bf_arg_2,__bf_arg_3)");
    expect(buildFunctionProgram("java",solution,contract,"[0,true,[],[]]").code).toBe(first.code);
    expect(()=>buildFunctionProgram("java",solution,contract,'[0,true,["bad"],[]]')).toThrow();
  });
  it("supports zero-argument Java functions without input",()=>{
    const contract:FunctionContract={name:"ready",parameters:[],returns:"bool"};
    const program=buildFunctionProgram("java","class Solution {boolean ready(){return true;}}",contract,"[]");
    expect(program.stdin).toBe("");
    expect(program.code).toContain("new Solution().ready()");
  });
  it("compares typed output rather than whitespace or substring tricks",()=>{
    const contract:FunctionContract={...sum,returns:"int[]"};
    expect(functionOutputMatches("[1, 2]\n","[1,2]",contract)).toBe(true);
    expect(functionOutputMatches("[2,1]","[1,2]",contract)).toBe(false);
    expect(functionOutputMatches("debug\n[1,2]","[1,2]",contract)).toBe(false);
    expect(supportsFunctionContract("c",contract)).toBe(false);
  });
});
