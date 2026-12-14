import test from "node:test";
import assert from "node:assert/strict";
import {allowedParent,frameAncestorSources,expectedPolicySources} from "./staging-policy.mjs";
const p={parents:["https://old.bountycode-staging.pages.dev"],parentSuffixes:[".bountycode-staging.pages.dev"]};
test("exact and subdomain origins",()=>{assert.equal(allowedParent(p,p.parents[0]),true);assert.equal(allowedParent(p,"https://feature-browser-first-compil.bountycode-staging.pages.dev"),true);});
test("rejects lookalikes, base and insecure origins",()=>{for(const x of ["https://bountycode-staging.pages.dev","https://evil-bountycode-staging.pages.dev","https://x.bountycode-staging.pages.dev.evil.net","http://old.bountycode-staging.pages.dev"])assert.equal(allowedParent(p,x),false);});
test("checks actual CSP directive",()=>{assert.deepEqual(frameAncestorSources("default-src 'none'; frame-ancestors "+expectedPolicySources(p).join(" ")+"; object-src 'none'"),expectedPolicySources(p));assert.equal(frameAncestorSources("default-src 'none'"),null);});
