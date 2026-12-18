import {test} from "node:test";
import assert from "node:assert/strict";
import {conservativeNativeSchedule as low} from "./host/bountyforge/native-schedule.mjs";

test("desktop WebKit and iOS use conservative native initialization",()=>{
  assert.equal(low({userAgent:"Mozilla/5.0 AppleWebKit/605.1.15 Version/18.0 Safari/605.1.15"}),true);
  assert.equal(low({userAgent:"iPhone AppleWebKit/605.1.15 CriOS/140.0"}),true);
  assert.equal(low({platform:"MacIntel",maxTouchPoints:5,userAgent:"AppleWebKit/605.1.15"}),true);
});
test("low-memory Chromium uses conservative initialization",()=>{
  assert.equal(low({userAgent:"AppleWebKit/537.36 Chrome/140.0",deviceMemory:4}),true);
});
test("desktop Chromium and Firefox retain parallel initialization",()=>{
  assert.equal(low({userAgent:"AppleWebKit/537.36 Chrome/140.0",deviceMemory:8}),false);
  assert.equal(low({userAgent:"Mozilla/5.0 Gecko/20100101 Firefox/140.0"}),false);
  assert.equal(low(undefined),false);
});
