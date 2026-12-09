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
    expect(buildFunctionProgram("c","int sum(int*a,int n){return n;}",sum,"[[1,2]]").code).toContain("sum(__bf_arg_0,2)");
    expect(buildFunctionProgram("cpp","int sum(std::vector<int> a){return a.size();}",sum,"[[1,2]]").code).toContain("sum(__bf_arg_0)");
    expect(buildFunctionProgram("java","public class Solution {int sum(int[] a){return a.length;}}",sum,"[[1,2]]").code).toContain("new Solution().sum(__bf_arg_0)");
    expect(buildFunctionProgram("python","def sum(a): return len(a)",sum,"[[1,2]]").stdin).toBe("[[1,2]]");
  });
  it("compares typed output rather than whitespace or substring tricks",()=>{
    const contract:FunctionContract={...sum,returns:"int[]"};
    expect(functionOutputMatches("[1, 2]\n","[1,2]",contract)).toBe(true);
    expect(functionOutputMatches("[2,1]","[1,2]",contract)).toBe(false);
    expect(functionOutputMatches("debug\n[1,2]","[1,2]",contract)).toBe(false);
    expect(supportsFunctionContract("c",contract)).toBe(false);
  });
});
