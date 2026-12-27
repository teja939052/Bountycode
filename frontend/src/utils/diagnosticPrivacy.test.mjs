import test from "node:test";
import assert from "node:assert/strict";
import {diagnosticCategory,safeLocation} from "./diagnosticPrivacy.mjs";
test("only low-cardinality diagnostics are returned",()=>{
 assert.equal(diagnosticCategory("Error: access_token=secret-value"),"unexpected");
 assert.equal(diagnosticCategory("Failed to fetch student@example.edu"),"network");
 assert.equal(diagnosticCategory("Session changed: old JWT"),"session");
});
test("URL query, fragment, and identifiers are discarded",()=>{
 assert.equal(safeLocation("https://example.org/auth/callback?code=secret#access_token=secret"),"/auth");
 assert.equal(safeLocation("https://example.org/lessons/private-lesson-id"),"/lessons");
 assert.equal(safeLocation("https://example.org/student@example.edu"),"/other");
});
