// Independent, dependency-free verifier for the redirect normalization rule.
// Only the exact allowlisted subject is copied into the private probe directory.
import { safeReturnTo, returnState } from './subject.mts';
const seed = Number(process.argv[2]), count = Number(process.argv[3]);
if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff || !Number.isInteger(count) || count < 8 || count > 256) throw new Error('Invalid probe configuration');
const origin = 'https://bountycode.invalid';
const results = [];
function check(id, input, expected) {
  let output, passed = false;
  try {
    output = safeReturnTo(input);
    passed = typeof output === 'string' && output.startsWith('/') && !output.startsWith('//') &&
      new URL(output, origin).origin === origin && safeReturnTo(output) === output &&
      (expected === undefined || output === expected);
  } catch { passed = false; }
  results.push({id, passed, ...(passed ? {} : {input: JSON.stringify(input) ?? 'undefined', output: String(output)})});
}
const unsafe = ['/a/..//example.invalid', '/..//login/é/./é?q=synthetic#step', '/%5c/%2e%2e///lesson/login?q=synthetic#step', '/a/%2e%2e//example.invalid'];
unsafe.forEach((x,i) => check(`counterexample-${i}`, x, '/dashboard'));
const ordinary = ['/dashboard', '/lessons/a?x=1#step', '/prepare?area=companies&id=tcs_nqt#skills', '/lessons/a/../b?step=2#practice'];
ordinary.forEach((x,i) => check(`ordinary-${i}`, x, i===3 ? '/lessons/b?step=2#practice' : x));
const invalid = [null, undefined, 0, {}, [], true, 'https://example.invalid', '//example.invalid', '/login', '/api/v1', '/\\example.invalid', '/%2fexample.invalid'];
invalid.forEach((x,i) => check(`invalid-${i}`, x, '/dashboard'));
// Explicit existing contract: reject raw controls, relative paths, all
// network-path references (even same-origin), and auth/API routes regardless of case.
const contract = [
  ['raw-tab', '/les\tsons/a'], ['raw-newline', '/les\nsons/a'],
  ['raw-cr', '/les\rsons/a'], ['raw-nul', '/lessons/\u0000a'],
  ['raw-del', '/lessons/\u007fa'],
  ['relative', 'lessons/a'], ['query-only', '?step=1'], ['fragment-only', '#step'],
  ['network-same-origin', '//bountycode.invalid/lessons/a'],
  ['network-same-origin-port', '//bountycode.invalid:443/lessons/a'],
  ['case-login', '/LOGIN'], ['case-register', '/Register?x=1'],
  ['case-api', '/API/v1'], ['case-onboarding', '/OnBoarding'],
  ['case-forgot', '/Forgot-Password'], ['case-reset', '/RESET-PASSWORD'],
];
for (const [id, input] of contract) check(`contract-${id}`, input, '/dashboard');
const locations = [
  [{pathname:'/lessons/a',search:'?mission=abc',hash:'#step'}, '/lessons/a?mission=abc#step'],
  [{pathname:'/prepare',search:'',hash:'#skills'}, '/prepare#skills'],
  [{pathname:'/LOGIN',search:'?x=1',hash:'#step'}, '/dashboard'],
];
for (const [i, [input, expected]] of locations.entries()) {
  let output, passed = false;
  try {
    output = returnState(input);
    passed = output !== null && typeof output === 'object' &&
      Object.keys(output).length === 1 && output.returnTo === expected;
  } catch { passed = false; }
  results.push({id:`return-state-${i}`, passed, ...(passed ? {} : {input:JSON.stringify(input),output:JSON.stringify(output) ?? 'undefined'})});
}
let state = (seed ^ 0x9e3779b9) >>> 0;
function random() { state = (Math.imul(state, 1664525) + 1013904223) >>> 0; return state / 0x100000000; }
const segments = ['a', 'lesson', '.', '..', '%2e', '%2e%2e', '', 'login', '%2f', '\\', 'é', '%5c'];
for (let i=0; i<count; i++) {
  const n=1+Math.floor(random()*7);
  const path='/' + Array.from({length:n},()=>segments[Math.floor(random()*segments.length)]).join('/');
  check(`generated-${i}`, path+(i%2?'?q=synthetic#step':''));
  const local=`/lessons/synthetic-${i}?step=${i}#practice`;
  check(`preserve-${i}`, local, local);
}
// Explicit parser fault, not an ordinary user-input counterexample.
const NativeURL = globalThis.URL;
let faultOutput, originReads = 0, faultPassed = false;
try {
  globalThis.URL = class extends NativeURL {
    get origin() { originReads++; return 'https://foreign.invalid'; }
  };
  faultOutput = safeReturnTo('/lessons/parser-fault?x=1#step');
  faultPassed = faultOutput === '/dashboard' && originReads === 1;
} finally {
  globalThis.URL = NativeURL;
}
results.push({id:'fault-parser-foreign-origin', passed:faultPassed,
  ...(faultPassed ? {} : {output:String(faultOutput), originReads})});
console.log(JSON.stringify({schema:1, seed, count, results}));
process.exitCode = results.every(x=>x.passed) ? 0 : 1;
