// Run against a staging frontend and its pinned runtime, without credentials.
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const [app, runtime] = process.argv.slice(2).map(url => new URL(url).origin);
assert(app && runtime && app !== runtime);
const repeats = Number(process.env.BOUNTYFORGE_PUBLIC_RUNS || 2);
const editDelay = Number(process.env.BOUNTYFORGE_EDIT_PAUSE_MS || 0);
assert(Number.isInteger(repeats) && repeats >= 2 && repeats <= 100);
assert(Number.isSafeInteger(editDelay) && editDelay >= 0 && editDelay <= 60000);
const gate = process.env.BOUNTYFORGE_REQUIRE_SPEED_GATE === 'true';
const requirePrimedJava = process.env.BOUNTYFORGE_REQUIRE_PRIMED_JAVA === 'true';
const entry = process.env.BOUNTYFORGE_EXPECT_ENTRY;
const expectedInventory = process.env.BOUNTYFORGE_EXPECT_INVENTORY_SHA256;
const budgets = {c:1000,cpp:1000,python:250,java:250};
if (process.env.BOUNTYFORGE_WARM_BUDGET_MS !== undefined) {
  const target=Number(process.env.BOUNTYFORGE_WARM_BUDGET_MS);
  assert(Number.isSafeInteger(target) && target>0, 'Invalid warm latency target');
  for (const lang of Object.keys(budgets)) budgets[lang]=Math.min(budgets[lang],target);
}
if (gate) {
  assert(repeats >= 21, 'Speed gate requires at least 20 warm samples');
  assert(entry?.startsWith('/'), 'Pin the staging frontend entry');
  assert.match(expectedInventory || '', /^[a-f0-9]{64}$/, 'Pin the runtime inventory SHA-256');
}
const cases = { c:'42', cpp:'1 2 3 4', python:'[1, 2, 3, 4]', java:'42' };
const browser = await chromium.launch({executablePath:process.env.BOUNTYFORGE_EXECUTABLE_PATH});
async function verifyInventory(page) {
  if (!expectedInventory) return;
  const response = await page.request.get(runtime+'/runtime-inventory.json',{timeout:15000,maxRedirects:0});
  assert.equal(response.status(),200);
  const actual = createHash('sha256').update(await response.body()).digest('hex');
  assert.equal(actual,expectedInventory,'Staging runtime inventory changed');
}
try {
  for (const lang of ['landing', ...(process.env.BOUNTYFORGE_LANGUAGES || 'c,cpp,python,java').split(',')]) {
    const page = await browser.newPage();
    await page.addInitScript(origin => {
      if (window !== top) return;
      window.runtimeEvidence = [];
      // Use the browser's own monotonic clock, not Playwright action/wait time.
      // Only a new Run click followed by the expected result DOM may complete
      // a sample. Placeholder text and a previous run's output don't qualify.
      window.runTiming = null;
      document.addEventListener('click', event => {
        const run = event.target.closest?.('button.bf-run');
        if (!run || run.disabled || run.textContent.trim() !== 'Run code' ||
            !window.runTiming || window.runTiming.start !== undefined) return;
        window.runTiming.start = performance.now();
        window.runTiming.evidenceFrom = window.runtimeEvidence.length;
      }, true);
      const monitor = new MutationObserver(() => {
        const sample = window.runTiming;
        if (!sample || sample.start === undefined || sample.outputMs !== undefined) return;
        const run = document.querySelector('button.bf-run');
        const result = document.querySelector('.bf-output-result');
        if (run?.disabled || !result) sample.sawPending = true;
        if (sample.sawPending && run && !run.disabled && run.textContent.trim() === 'Run code' &&
            result?.textContent.trim() === sample.expected)
          sample.outputMs = performance.now()-sample.start;
      });
      monitor.observe(document, {subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:['disabled']});
      window.addEventListener('message', ({origin:sender,data}) => {
        if (origin !== sender || data?.protocol !== 'bountyforge-v1') return;
        const {type,phase,stage,loaded,total,phases} = data;
        window.runtimeEvidence.push({type,phase,stage,loaded,total,phases,ms:Math.round(performance.now())});
      });
    },runtime);
    let entrySeen = false;
    const transfers = [];
    page.on('response', response => {
      if (new URL(response.url()).origin !== runtime) return;
      const size = response.request().sizes().then(s => s.responseBodySize >= 0 ? s.responseBodySize : null, () => null);
      transfers.push(size);
    });
    let assets = 0;
    const violations = [];
    page.on('request', request => {
      const url = new URL(request.url());
      if (url.origin === app && url.pathname === entry) entrySeen = true;
      if (url.origin === runtime) assets++;
      if (url.hostname.endsWith('.bountyforge-runtime.pages.dev') && url.origin !== runtime ||
          /\/api\/.*(compiler|execute|submission)/.test(url.pathname)) violations.push(url.pathname);
    });
    page.on('pageerror', e => violations.push(e.name));
    const start = Date.now();
    await page.goto(app + (lang === 'landing' ? '/' : '/compiler/' + lang + '/'), {waitUntil:'domcontentloaded'});
    assert.equal(new URL(page.url()).origin, app);
    if (entry) assert(entrySeen, 'Staging frontend changed during certification');
    if (lang === 'landing') {
      await page.waitForLoadState('load');
      assert.equal(assets, 0);
    } else {
      assert(Object.hasOwn(cases,lang));
      await verifyInventory(page);
      await page.locator('#compiler-stdin').fill('41');
      const signals = await page.evaluate(() => ({network:navigator.connection?.effectiveType,
        saveData:navigator.connection?.saveData, memory:navigator.deviceMemory,
        cores:navigator.hardwareConcurrency, visibility:document.visibilityState}));
      const status = page.getByRole('status');
      console.log({lang,signals,status:await status.allTextContents()});
      if (lang !== 'python' && process.env.BOUNTYFORGE_IMMEDIATE_RUN !== 'true') {
        try {
          const outcome = status.filter({hasText:lang === 'java'
            ? /Java runtime ready|Java draft ready|deferred|failed/i : /draft ready|deferred|failed/i}).first();
          await outcome.waitFor({timeout:245000});
          const message = await outcome.innerText();
          assert.doesNotMatch(message,/failed/i);
          if (/deferred/i.test(message)) console.log({lang,preparation:"deferred",message});
        } catch (error) {
          console.error({lang,assets,violations,status:await status.allTextContents(),events:await page.evaluate(()=>window.runtimeEvidence.slice(-8))});
          throw error;
        }
      }
      const beforeRunMs = Date.now() - start;
      const timings = [];
      for (let i=0;i<repeats;i++) {
        if (i && editDelay) await page.waitForTimeout(editDelay);
        const input = String(41+i);
        const expected = ['c','java'].includes(lang) ? String(Number(input)+1) : cases[lang];
        await page.locator('#compiler-stdin').fill(input);
        await page.evaluate(expected => { window.runTiming = {expected}; },expected);
        const t = Date.now();
        const from = transfers.length;
        await page.getByRole('button',{name:'Run code',exact:true}).click();
        await page.locator('.bf-output-result').waitFor({timeout:260000});
        await page.getByRole('button',{name:'Run code',exact:true}).waitFor({timeout:260000});
        const result = (await page.locator('pre[aria-live="polite"]').innerText()).trim();
        assert.equal(result, expected);
        await page.waitForFunction(()=>Number.isFinite(window.runTiming?.outputMs),{},{timeout:15000});
        const wallMs = Date.now()-t;
        const {outputMs:runMs, profile} = await page.evaluate(()=>{
          const {outputMs,evidenceFrom}=window.runTiming;
          return {outputMs,profile:window.runtimeEvidence.slice(evidenceFrom).filter(x=>x.phases).at(-1)?.phases};
        });
        const bodies = await Promise.all(transfers.slice(from));
        timings.push(runMs);
        if(requirePrimedJava && lang==='java' && i>0){
          assert.equal(profile?.guestVmPrepared,1,'Warm Java sample did not consume a ready empty JVM');
          assert(Number.isFinite(profile?.['executionStage_execution-vm-prepared']), 'Missing trusted Rust prepared-VM marker');
          assert(Number.isFinite(profile?.guestVmPrepareMs), 'Missing background VM preparation timing');
        }
        console.log(JSON.stringify({lang,input,beforeRunMs,runMs,wallMs,result,assets,bodies,violations,profile}));
      }
      const warm = timings.slice(1).sort((a,b)=>a-b);
      const percentile = p => warm[Math.ceil(p*warm.length)-1];
      const p95=percentile(.95);
      const speedPass=p95<budgets[lang];
      console.log(JSON.stringify({lang,editDelay,metric:'browser-click-to-output-dom-ms',
        first:timings[0],warmSamples:warm.length,p50:percentile(.5),p95,max:warm.at(-1),
        budgetMs:budgets[lang],speedPass,gate,requirePrimedJava,expectedInventory}));
      assert(assets > 0);
      await verifyInventory(page);
      if (gate) assert(speedPass,`${lang} warm p95 ${p95}ms exceeds strict ${budgets[lang]}ms target`);
    }
    assert.deepEqual(violations, []);
    console.log({lang,assets,violations});
    await page.close();
  }
} finally { await browser.close(); }

