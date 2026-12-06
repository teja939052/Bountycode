import { describe, expect, it } from "vitest";
import { mapCompanyMockCatalog } from "./companyMockCatalog";

describe("server-owned company mock catalog", () => {
  it("does not invent unavailable companies", () => expect(mapCompanyMockCatalog([])).toEqual([]));
  it("preserves server identity and timing", () => {
    expect(mapCompanyMockCatalog([{id:"tcs",name:"TCS",description:"Coding practice",total_time_minutes:40,rounds_count:1,passing_score:60}])).toEqual([expect.objectContaining({id:"tcs",duration:40,passingScore:60,sections:["Coding"]})]);
  });
});
