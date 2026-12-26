// Narrow, opt-in cold-start changes on top of the established BrowserCC patch.
// Do not change the legacy patch: previous pinned package rebuilds must remain exact.
import {readFileSync,writeFileSync} from "node:fs";
import {patchBrowserCc} from "./browsercc-patch.mjs";
function replaceExact(source,before,after){
  if(source.split(before).length!==2)throw Error("Unexpected BrowserCC startup patch anchor");
  return source.replace(before,()=>after);
}
export function patchStartupBrowserCc(path,options={}){
  patchBrowserCc(path,options);
  let source=readFileSync(path,"utf8");
  source=replaceExact(source,"            const stored = await Promise.race([\n                sysroot.cacheWrite,\n                new Promise(resolve => setTimeout(() => resolve(false), 2000)),\n            ]);\n            stage(stored ? \"sysroot:cache-stored\" : \"sysroot:cache-store-pending\");\n","            // Disk persistence is optional. The sysroot has already been\n            // decoded and verified; a slow cache write cannot hold up Run.\n            stage(\"sysroot:cache-store-pending\");\n            void sysroot.cacheWrite.catch(() => {});\n");
  writeFileSync(path,source);
}
