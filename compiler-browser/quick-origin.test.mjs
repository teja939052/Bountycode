import test from "node:test";
import assert from "node:assert/strict";
import { quickOrigin } from "../frontend/scripts/quick-origin.mjs";

test("candidate Pages branch uses a runtime that allows its parent origin", () => {
  assert.equal(quickOrigin({ CF_PAGES: "1", CF_PAGES_BRANCH: "bc-fast-0172" }), "https://09ff3cb0.bountyforge-runtime.pages.dev");
  assert.equal(quickOrigin({ CF_PAGES: "1", CF_PAGES_BRANCH: "main" }), "https://c79447ba.bountyforge-runtime.pages.dev");
  assert.equal(quickOrigin({ CF_PAGES: "1", CF_PAGES_BRANCH: "unapproved" }), "");
});
