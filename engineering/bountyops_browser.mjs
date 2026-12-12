// Anonymous, loopback-only Chromium smoke probe. No credentials or provider calls.
import { createRequire } from 'node:module';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
const BASE = 'http://127.0.0.1:4173';
export const routes = ['/', '/login', '/register', '/forgot-password', '/pricing', '/terms', '/privacy', '/demo/journey', '/dashboard', '/admin', '/compiler', '/prepare', '/question-bank', '/security/mfa', '/onboarding'];
export function expectedPath(route) { return routes.indexOf(route) >= 8 ? '/login' : route; }
export function expectedAuth(url, method, status) {
  const u = new URL(url);
  return u.origin === BASE && status === 401 && ((u.pathname === '/api/v1/auth/me' && method === 'GET') || (u.pathname === '/api/v1/auth/refresh' && method === 'POST'));
}
export function allowed(url, method) {
  const u = new URL(url);
  return u.origin === BASE && (['GET','HEAD','OPTIONS'].includes(method) || (method === 'POST' && ['/api/v1/auth/refresh','/api/v1/analytics/track'].includes(u.pathname)));
}
async function main() {
  const require = createRequire(path.join(process.argv[2], 'package.json'));
  const { chromium } = require('playwright');
  const browser = await chromium.launch({headless:true});
  const results = [];
  try {
    for (const route of routes) {
      const result = {route, finalPath:null, pageErrors:0, consoleErrors:0, unexpectedHttp:0, localRequestFailures:0, blockedExternal:0, blockedLocal:0, expectedAuth:0, rendered:false, status:'FAIL'};
      let context;
      try {
        context = await browser.newContext({serviceWorkers:'block', extraHTTPHeaders:{DNT:'1','Sec-GPC':'1'}, acceptDownloads:false});
        const page = await context.newPage();
        const intentional = new Set();
        await context.route('**/*', async r => {
          const req = r.request();
          if (!allowed(req.url(),req.method())) {
            intentional.add(req);
            if (new URL(req.url()).origin === BASE) result.blockedLocal++;
            else result.blockedExternal++;
            await r.abort('blockedbyclient');
          } else await r.continue();
        });
        // Deny all WebSocket connections; this smoke does not exercise realtime features.
        await context.routeWebSocket('**/*', ws => ws.close());
        page.on('pageerror', () => result.pageErrors++);
        // Resource-load console messages duplicate response/requestfailed evidence.
        page.on('console', msg => { if (msg.type()==='error' && !/^Failed to load resource:/.test(msg.text())) result.consoleErrors++; });
        page.on('requestfailed', req => { if (new URL(req.url()).origin===BASE && !intentional.has(req)) result.localRequestFailures++; });
        page.on('response', res => {
          if (res.status() < 400 || new URL(res.url()).origin !== BASE) return;
          if (expectedAuth(res.url(),res.request().method(),res.status())) result.expectedAuth++;
          else result.unexpectedHttp++;
        });
        const response = await page.goto(BASE+route,{waitUntil:'domcontentloaded',timeout:15000});
        if (!response || response.status() !== 200) throw Error('navigation');
        await page.waitForURL(u=>u.origin===BASE && u.pathname===expectedPath(route),{timeout:15000});
        await page.waitForFunction(()=>document.body?.innerText.trim().length>20,{},{timeout:10000});
        await page.waitForTimeout(2000);
        const u = new URL(page.url());
        result.finalPath = u.origin===BASE ? u.pathname : null;
        result.rendered = await page.evaluate(()=>{const t=document.body?.innerText||'';return t.trim().length>20 && !/app could not start|something went wrong|boot-time error|unexpected application error/i.test(t);});
      } catch { result.error='NAVIGATION_OR_BROWSER_FAILURE'; }
      finally { if(context) {try {await context.close();} catch {result.error='CONTEXT_CLOSE_FAILURE';}} }
      if (!result.error && result.finalPath===expectedPath(route) && result.rendered && !['pageErrors','consoleErrors','unexpectedHttp','localRequestFailures','blockedLocal'].some(k=>result[k])) result.status='PASS';
      results.push(result);
    }
  } finally { await browser.close(); }
  process.stdout.write(JSON.stringify({schema:'bountyops.browser-worker/v1',results}));
}
if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) main().catch(()=>{process.stderr.write('Browser worker failed\n');process.exitCode=1;});
