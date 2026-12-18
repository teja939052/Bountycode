// Run against a staging frontend and its pinned runtime, without credentials.
import {chromium} from 'playwright';
import assert from 'node:assert/strict';
const [app, runtime] = process.argv.slice(2).map(url => new URL(url).origin);
assert(app && runtime && app !== runtime);
const browser = await chromium.launch({executablePath:process.env.BOUNTYFORGE_EXECUTABLE_PATH});
const cases = { c:'42', cpp:'1 2 3 4', python:'[1, 2, 3, 4]', java:'42' };
try {
  for (const lang of ['landing', ...(process.env.BOUNTYFORGE_LANGUAGES || 'c,cpp,python,java').split(',')]) {
    const page = await browser.newPage();
    const entry = process.env.BOUNTYFORGE_EXPECT_ENTRY;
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
      await page.locator('#compiler-stdin').fill('41');
      const signals = await page.evaluate(() => ({network:navigator.connection?.effectiveType,
        saveData:navigator.connection?.saveData, memory:navigator.deviceMemory,
        cores:navigator.hardwareConcurrency, visibility:document.visibilityState}));
      const status = page.getByRole('status');
      console.log({lang,signals,status:await status.allTextContents()});
      if (lang !== 'python' && process.env.BOUNTYFORGE_IMMEDIATE_RUN !== 'true') {
        try {
          await status.filter({hasText:lang === 'java' ? /Java runtime ready/ : /draft ready/})
            .first().waitFor({timeout:245000});
        } catch (error) {
          console.error({lang,assets,violations,status:await status.allTextContents()});
          throw error;
        }
      }
      const readyMs = Date.now() - start;
      for (const input of ['41','42']) {
        await page.locator('#compiler-stdin').fill(input);
        const t = Date.now();
        const from = transfers.length;
        await page.getByRole('button',{name:'Run code',exact:true}).click();
        await page.locator('pre[aria-live="polite"]').filter({hasText:/\S/}).first().waitFor({timeout:260000});
        await page.getByRole('button',{name:'Run code',exact:true}).waitFor({timeout:260000});
        const result = (await page.locator('pre[aria-live="polite"]').innerText()).trim();
        assert.equal(result, ['c','java'].includes(lang) ? String(Number(input)+1) : cases[lang]);
        const runMs = Date.now()-t;
        const bodies = await Promise.all(transfers.slice(from));
        console.log({lang,input,readyMs,runMs,result,assets,bodies,violations});
      }
      assert(assets > 0);
    }
    assert.deepEqual(violations, []);
    console.log({lang,assets,violations});
    await page.close();
  }
} finally { await browser.close(); }
