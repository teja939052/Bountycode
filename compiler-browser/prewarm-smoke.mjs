import { chromium } from "playwright";
import assert from "node:assert/strict";

const app = new URL(process.argv[2] || "https://bountycode.pages.dev").origin;
const newline = String.fromCharCode(10);
const backslash = String.fromCharCode(92);
const cases = {
  c: [
    ["#include <stdio.h>", 'int main(){int n;scanf("%d",&n);long s=0;for(int i=1;i<=n;i++)s+=i;printf("%ld' + backslash + 'n",s);}'].join(newline),
    "C",
  ],
  cpp: [
    ["#include <iostream>", "int main(){int n;std::cin>>n;long long s=0;for(int i=1;i<=n;i++)s+=i;std::cout<<s<<std::endl;}"].join(newline),
    "C++",
  ],
  python: [
    ["n=int(input())", "sum_value=0", "for i in range(1,n+1):", "    sum_value+=i", "print(sum_value)"].join(newline),
    "Python",
  ],
  java: [
    ["import java.util.Scanner;", "public class Main { public static void main(String[] args){ Scanner sc=new Scanner(System.in); int n=sc.nextInt(); long sum=0; for(int i=1;i<=n;i++) sum+=i; System.out.println(sum); } }"].join(newline),
    "Java",
  ],
};

const browser = await chromium.launch({executablePath:process.env.BOUNTYFORGE_EXECUTABLE_PATH});
try {
  for (const [language, [source, displayName]] of Object.entries(cases)) {
    const page = await browser.newPage({
      isMobile: true,
      hasTouch: true,
      viewport: { width: 390, height: 844 },
    });
    await page.addInitScript(() => {
      Object.defineProperty(navigator, "deviceMemory", { value: 2 });
      Object.defineProperty(navigator, "hardwareConcurrency", { value: 2 });
    });
    const errors = [];
    page.on("pageerror", error => errors.push(error.name));
    page.on("request", request => {
      const path = new URL(request.url()).pathname;
      if (/\/api\/.*(compiler|execute|submission)/.test(path)) errors.push("unexpected-api");
      if (path.startsWith("/bountyforge/quick/")) errors.push("unexpected-quick-runtime");
    });
    const navigationStart = Date.now();
    await page.goto(app + "/compiler/" + language + "/", {
      waitUntil: "domcontentloaded",
      timeout: 60000,
    });
    assert.equal(await page.getByRole("checkbox",{name:"Always use full compiler"}).count(),0);
    const light = page.getByRole("button",{name:"Light editor",exact:true});
    if (await light.isVisible()) await light.click();
    await page.getByLabel("Source code", { exact: true }).fill(source);
    await page.locator("#compiler-stdin").fill("10");
    // Python preparation acknowledges an empty interpreter prime, not
    // completed startup. For Python, the first run includes any remaining
    // preparation. For the native/JVM compiler, wait for real readiness.
    if(language !== "python") await page.getByText("Ready to run.",{exact:true}).waitFor({timeout:245000});
    const beforeRunMs = Date.now() - navigationStart;
    const runStart = Date.now();
    await page.getByRole("button", { name: "Run code", exact: true }).click();
    await page.getByRole("button", { name: "Run code", exact: true }).waitFor({timeout:245000});
    await page.getByLabel("Run response time").waitFor({timeout:245000});
    const output = (await page.locator("pre[aria-live='polite']").innerText()).trim();
    const fullRunMs = Date.now() - runStart;
    console.log(JSON.stringify({ language, beforeRunMs, fullRunMs, responseTime:await page.getByLabel("Run response time").innerText(), output, errors }));
    assert.equal(output, "55");
    assert.deepEqual(errors, []);
    await page.close();
  }
} finally {
  await browser.close();
}
