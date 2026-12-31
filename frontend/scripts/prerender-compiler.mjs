import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname } from "node:path";
import { fileURLToPath } from "node:url";

import {quickOrigin} from "./quick-origin.mjs";
const dist = new URL("../dist/", import.meta.url);
const runtime = quickOrigin(process.env);
const fullRuntime = process.env.VITE_BROWSER_COMPILER_FULL_ORIGIN || (process.env.CF_PAGES_BRANCH === "main" ? "https://main.bountyforge-runtime.pages.dev" : runtime);
const canonicalOrigin = process.env.PUBLIC_CANONICAL_ORIGIN || "https://bountycode.pages.dev";
const rawBuildSha = process.env.VITE_BUILD_SHA || process.env.CF_PAGES_COMMIT_SHA || process.env.GITHUB_SHA || "";
const buildSha = /^[0-9a-f]{7,64}$/i.test(rawBuildSha) ? rawBuildSha : "local";
const languages = {
  c: { name: "C", title: "Online C Compiler", description: "Write, compile and run C online in your browser with BountyCode.", example: "Read a number, transform it, and print the result." },
  cpp: { name: "C++", title: "Online C++ Compiler", description: "Write, compile and run C++ online in your browser with BountyCode.", example: "Use vectors, algorithms and standard input in a fast browser workspace." },
  python: { name: "Python", title: "Online Python Compiler", description: "Write, compile and run Python online in your browser with BountyCode.", example: "Read input, transform a list, and inspect the output immediately." },
  java: { name: "Java", title: "Online Java Compiler", description: "Write, compile and run Java online in your browser with BountyCode.", example: "Practice Scanner input, classes and the Java standard library without installing a JDK." },
};

const base = await readFile(new URL("index.html", dist), "utf8");
let scriptTags = base.match(/<script[^>]+src="[^"]+"[^>]*><\/script>/g)?.join("\n") || "";
let stylesheetTags = base.match(/<link[^>]+rel="stylesheet"[^>]*>/g)?.join("\n") || "";
if (runtime) {
  // Direct compiler visits should not fetch the student dashboard, auth,
  // analytics, third-party fonts or the rest of the app's CSS.
  const {build} = await import("vite");
  const react = (await import("@vitejs/plugin-react")).default;
  const root = fileURLToPath(new URL("../",import.meta.url));
  const result = await build({
    root,configFile:false,publicDir:false,plugins:[react()],logLevel:"warn",
    resolve:{dedupe:["react","react-dom","react-router-dom"]},
    define:Object.fromEntries(Object.entries({
      VITE_BROWSER_COMPILER_ORIGIN:runtime,VITE_BROWSER_COMPILER_ENABLED:"true",
      VITE_BROWSER_COMPILER_FULL_ORIGIN:fullRuntime,
      VITE_BOUNTYFORGE_QUICK:"true",VITE_BROWSER_JAVA_SPLIT_WORKERS:"true",
      VITE_BROWSER_JAVA_PREWARM:"true",VITE_BUILD_SHA:buildSha,
    }).map(([key,value])=>["import.meta.env."+key,JSON.stringify(value)])),
    build:{target:"es2020",outDir:fileURLToPath(dist),emptyOutDir:false,copyPublicDir:false,
      rollupOptions:{input:fileURLToPath(new URL("../src/compiler-entry.tsx",import.meta.url))}},
  });
  const entry = result.output.find(item=>item.type==="chunk" && item.isEntry);
  if (!entry) throw Error("Public compiler entry missing");
  scriptTags = `<script type="module" crossorigin src="/${entry.fileName}"></script>`;
  const postcss = (await import("postcss")).default;
  const tailwind = (await import("tailwindcss")).default;
  const config = (await import("../tailwind.config.js")).default;
  const source = await readFile(new URL("../src/pages/PublicCompiler.tsx",import.meta.url),"utf8");
  // The app-wide safelist expands dynamic dashboard colours to over 1 MB.
  // This page spells out each class, including its conditional variants.
  const {css} = await postcss([tailwind({...config,safelist:[],content:[{raw:source,extension:"tsx"}]})])
    .process("@tailwind base;@tailwind components;@tailwind utilities;",{from:undefined});
  const componentStyles = result.output.filter(item => item.type === "asset" && item.fileName.endsWith(".css"))
    .map(item => `<link rel="stylesheet" href="/${item.fileName}">`).join("");
  const fullPreconnect = fullRuntime !== runtime ? `<link rel="preconnect" href="${fullRuntime}" crossorigin>` : "";
  stylesheetTags = `<link rel="preconnect" href="${runtime}">${fullPreconnect}<link rel="modulepreload" href="/${entry.fileName}"><style>${css}</style>${componentStyles}`;
}

function staticBody(language, examples = false) {
  const name = language ? languages[language].name : "C, C++, Python and Java";
  const heading = language ? `${name} ${examples ? "programming examples" : "online compiler"}` : "Free online compiler";
  const copy = language ? languages[language].description : "Write, compile and execute C, C++, Python and Java directly in your browser. No installation or signup required.";
  const links = Object.entries(languages).map(([id, item]) => `<a href="/compiler/${id}">${item.name}</a>`).join(" · ");
  const extra = language ? `<h2>${name} programming examples</h2><p>${languages[language].example}</p><p><a href="/compiler/${language}/examples">Explore ${name} examples</a></p>` : `<h2>Choose a language</h2><p>${links}</p>`;
  return `<main id="root"><article><p>POWERED BY BOUNTYFORGE</p><h1>${heading}</h1><p>${copy}</p><nav aria-label="Compiler languages">${links}</nav>${examples ? `<section><h2>${name} examples</h2><p>${languages[language].example}</p><p><a href="/compiler/${language}">Open the ${name} compiler</a></p></section>` : extra}<p><a href="/">Learn with BountyCode</a> · <a href="/register">Create a free account</a></p></article></main>`;
}

function page(route, language, examples = false) {
  const item = language ? languages[language] : null;
  const title = item ? `${item.title}${examples ? " Examples" : ""} | BountyCode` : "Free Online Compiler | BountyCode";
  const description = item ? `${item.description} ${examples ? "Browse runnable programming examples." : "No signup required."}` : "Write, compile and run C, C++, Python and Java online in your browser with BountyCode.";
  const canonical = `${canonicalOrigin}${route}`;
  const schema = JSON.stringify({ "@context": "https://schema.org", "@type": "SoftwareApplication", name: title.replace(" | BountyCode", ""), applicationCategory: "DeveloperApplication", operatingSystem: "Web", offers: { "@type": "Offer", price: "0", priceCurrency: "USD" }, url: canonical });
  const head = `<title>${title}</title><meta name="description" content="${description}"><meta name="bountycode-build" content="${buildSha}"><link rel="canonical" href="${canonical}"><meta property="og:title" content="${title}"><meta property="og:description" content="${description}"><meta property="og:url" content="${canonical}"><script type="application/ld+json">${schema}</script>${stylesheetTags}`;
  // Load only the small sandbox, in parallel with the editor. No program,
  // input, credentials or full runtime is sent during navigation.
  const bridge = !examples && runtime
    ? `<iframe hidden data-bf-quick title="Isolated quick practice" sandbox="allow-scripts allow-same-origin" referrerpolicy="no-referrer" src="${runtime}/bountyforge/quick/"></iframe>`
    : "";
  // Load the selected runtime bridge in parallel with the editor bundle.
  // The bridge cannot execute or prefetch a program without an explicit
  // protocol message; the application validates its origin before reuse.
  const selectedLanguage = language || "python";
  const fullBridge = !examples && runtime && fullRuntime
    ? `<iframe hidden data-bf-runtime="${selectedLanguage}" title="Isolated practice compiler" sandbox="allow-scripts allow-same-origin" referrerpolicy="no-referrer" src="${fullRuntime}${selectedLanguage === "java" ? "/ristretto/bountyforge/" : "/bountyforge/"}"></iframe>`
    : "";
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">${head}</head><body>${bridge}${fullBridge}${staticBody(language, examples)}${scriptTags}</body></html>`;
}

const routes = [
  ["/compiler", null, false],
  ...Object.keys(languages).flatMap((language) => [[`/compiler/${language}`, language, false], [`/compiler/${language}/examples`, language, true]]),
];
for (const [route, language, examples] of routes) {
  const target = fileURLToPath(new URL(`.${route}/index.html`, dist));
  await mkdir(dirname(target), { recursive: true });
  const html = page(route, language, examples);
  if (runtime && Buffer.byteLength(html) > 65536) throw Error(`Oversized compiler page: ${route}`);
  await writeFile(target, html, "utf8");
}
console.log(`Prerendered ${routes.length} public compiler routes.`);
