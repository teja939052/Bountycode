import {expect,it} from "vitest";
import {rolloutDsaLabIdentities,rolloutDsaLabIdentity} from "./rolloutDsaLabIdentities";
import {demoForLesson} from "./registry";
import {initialValues} from "./contracts";
import {matchesLearningBinding} from "../learningBindingIdentity";

it("reuses real source-bound animated DSA and subject models and rejects stale metadata",()=>{
  expect(Object.keys(rolloutDsaLabIdentities)).toHaveLength(32);
  for(const [slug,identity] of Object.entries(rolloutDsaLabIdentities)){
    const demo=demoForLesson(slug)!;
    expect(demo).toBeDefined();
    expect(demo.trace(initialValues(demo)).length).toBeGreaterThan(1);
    expect(matchesLearningBinding({version:identity.version,skill_id:identity.skillId},rolloutDsaLabIdentity(slug))).toBe(true);
    expect(matchesLearningBinding({version:"stale",skill_id:identity.skillId},identity)).toBe(false);
  }
  expect(rolloutDsaLabIdentity("unknown")).toBeUndefined();
});
