import assert from 'node:assert/strict';
import {test} from 'node:test';
import {expectedAuth,allowed,expectedPath,routes} from './bountyops_browser.mjs';
const b='http://127.0.0.1:4173';
test('auth exceptions constrained by origin, path, method, status',()=>{assert(expectedAuth(b+'/api/v1/auth/me','GET',401));assert(expectedAuth(b+'/api/v1/auth/refresh','POST',401));assert(!expectedAuth(b+'/api/v1/auth/me','POST',401));assert(!expectedAuth(b+'/api/v1/auth/refresh','POST',500));assert(!expectedAuth(b+'/api/v1/admin','GET',401));assert(!expectedAuth('https://example.invalid/api/v1/auth/me','GET',401));});
test('requests restricted to local origin and selected methods',()=>{assert(allowed(b+'/','GET'));assert(allowed(b+'/api/v1/auth/refresh','POST'));assert(!allowed(b+'/api/v1/payments','POST'));assert(!allowed('https://example.invalid/','GET'));assert(!allowed(b+'/api/v1/auth/me','DELETE'));});
test('route inventory',()=>{assert.equal(new Set(routes).size,15);assert.equal(expectedPath('/dashboard'),'/login');assert.equal(expectedPath('/demo/journey'),'/login');assert.equal(expectedPath('/pricing'),'/pricing');});
