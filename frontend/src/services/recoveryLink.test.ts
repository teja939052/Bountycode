import { describe, expect, it } from "vitest";
import { parseRecoveryLink } from "./recoveryLink";

describe("private recovery fragment",()=>{
  it("decodes only email and token",()=>{
    expect(parseRecoveryLink("#token=abc&email=a%2Bb%40example.com&next=https://elsewhere.example")).toEqual({token:"abc",email:"a+b@example.com"});
  });
  it("rejects oversized and missing inputs",()=>{
    expect(parseRecoveryLink("#token="+"x".repeat(257))).toEqual({token:"",email:""});
    expect(parseRecoveryLink("")).toEqual({token:"",email:""});
  });
});
