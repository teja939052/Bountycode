import { describe, expect, it } from "vitest";
import { compilerOrigin, normalizePracticeResult, supportsBrowserLanguage, visiblePracticeCases } from "./browserCompiler";
describe("browser compiler trust boundary", () => {
  it("admits exactly the four curriculum languages", () => {
    for (const lang of ["c","cpp","java","python"]) expect(supportsBrowserLanguage(lang)).toBe(true);
    expect(supportsBrowserLanguage("javascript")).toBe(false);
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
