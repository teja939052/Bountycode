import { describe, expect, it } from "vitest";
import { compilerPoolKey, compilerOrigin, normalizePracticeResult, supportsBrowserLanguage, visiblePracticeCases, isStandaloneProgram } from "./browserCompiler";
describe("browser compiler trust boundary", () => {
  it("admits exactly the four curriculum languages", () => {
    for (const lang of ["c","cpp","java","python"]) expect(supportsBrowserLanguage(lang)).toBe(true);
    expect(supportsBrowserLanguage("javascript")).toBe(false);
  });
  it("keeps function-only templates out of standalone local execution", () => {
    expect(isStandaloneProgram("cpp", "class Solution {};")).toBe(false);
    expect(isStandaloneProgram("cpp", "int main() {}")).toBe(true);
    expect(isStandaloneProgram("java", "public class Main {public static void main(String[] a){}}")).toBe(true);
    expect(isStandaloneProgram("python", "def solution(x): return x")).toBe(false);
    expect(isStandaloneProgram("python", "print(42)")).toBe(true);
  });
  it("shares only the native compiler pool across C and C++", () => {
    const origin = "https://runner.example.net";
    expect(compilerPoolKey(origin, "c")).toBe(compilerPoolKey(origin, "cpp"));
    expect(compilerPoolKey(origin, "java")).not.toBe(compilerPoolKey(origin, "c"));
    expect(compilerPoolKey(origin, "python")).not.toBe(compilerPoolKey(origin, "c"));
    expect(compilerPoolKey("https://other.example.net", "c")).not.toBe(compilerPoolKey(origin, "c"));
  });
  it("requires a separate HTTPS origin", () => {
    expect(compilerOrigin("https://runner.example.net", "https://app.example.com")).toBe("https://runner.example.net");
    for (const value of [undefined, "https://app.example.com", "http://runner.example.net", "https://runner.example.net/path"]) {
      expect(() => compilerOrigin(value, "https://app.example.com")).toThrow();
    }
  });
  it("never trusts client verdicts, rewards or evidence", () => {
    const r = normalizePracticeResult({ success:true, stdout:"42", stderr:"", exit_code:0, execution_time:0.1, verified:true, xp_gained:999 });
    expect(r.verified).toBe(false);
    expect(r).not.toHaveProperty("xp_gained");
    expect(normalizePracticeResult({...r, exit_code:1}).success).toBe(false);
    expect(() => normalizePracticeResult({success:true})).toThrow();
  });
  it("rejects hidden cases and excessive workloads", () => {
    expect(() => visiblePracticeCases([{input:"",expected:"",isHidden:true}])).toThrow();
    expect(() => visiblePracticeCases([])).toThrow();
    expect(() => visiblePracticeCases(Array(21).fill({input:"",expected:""}))).toThrow();
    expect(visiblePracticeCases([{input:"",expected:""}])).toHaveLength(1);
  });
});
