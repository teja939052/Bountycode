import test from "node:test";
import assert from "node:assert/strict";
import { compilerOriginForBuild } from "../frontend/scripts/compiler-origin.mjs";

test("approved branches use their full isolated runtime and unknown branches stay disabled", () => {
  assert.equal(compilerOriginForBuild({CF_PAGES:"1", CF_PAGES_BRANCH:"main"}), "https://main.bountyforge-runtime.pages.dev");
  assert.equal(compilerOriginForBuild({CF_PAGES:"1", CF_PAGES_BRANCH:"unapproved"}), "");
  assert.equal(compilerOriginForBuild({}), "");
});
