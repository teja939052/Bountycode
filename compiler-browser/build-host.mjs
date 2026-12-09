// Run on a networked Linux builder. No credentials or backend are required.
import {execFileSync} from "node:child_process";
import {cpSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync, rmSync} from "node:fs";
import {join, resolve, dirname} from "node:path";
import {tmpdir} from "node:os";
import {fileURLToPath} from "node:url";
const root=dirname(fileURLToPath(import.meta.url));
const out=resolve(process.argv[2]||join(root,"dist"));
const parents=(process.env.BOUNTYFORGE_PARENTS||"").split(",").filter(Boolean).map(value=>{
  const url=new URL(value);
  if(url.protocol!=="https:" || url.href!==url.origin+"/") throw new Error("Expected exact HTTPS parent origin");
  return url.origin;
});
if(!parents.length) throw new Error("Set BOUNTYFORGE_PARENTS to allowed application origins.");
mkdirSync(out,{recursive:true});
cpSync(join(root,"host"),out,{recursive:true});
const host=join(out,"bountyforge");
writeFileSync(join(host,"config.mjs"),"export const allowedParents = "+JSON.stringify(parents)+";\n");
const tmp=mkdtempSync(join(tmpdir(),"bountyforge-"));
function run(cmd,args,cwd=tmp){return execFileSync(cmd,args,{cwd,stdio:"inherit"});}
function pack(spec,folder){
  const name=JSON.parse(execFileSync("npm",["pack",spec,"--ignore-scripts","--json"],{cwd:tmp,encoding:"utf8"}))[0].filename;
  const dest=join(host,"vendor",folder);mkdirSync(dest,{recursive:true});
  run("tar",["-xzf",join(tmp,name),"--strip-components=1","-C",dest]);
}
function replaceOnce(path,oldValue,newValue){
  const source=readFileSync(path,"utf8");
  if(source.split(oldValue).length!==2) throw new Error("Upstream patch anchor changed: "+path);
  writeFileSync(path,source.replace(oldValue,newValue));
}
try {
  pack("browsercc@0.1.1","browsercc");
  pack("@bjorn3/browser_wasi_shim@0.4.2","wasi");
  pack("pyodide@0.27.7","pyodide");
  const upstream=join(tmp,"ristretto");
  run("git",["init",upstream]);
  run("git",["remote","add","origin","https://github.com/theseus-rs/ristretto.git"],upstream);
  run("git",["fetch","--depth=1","origin","f60197c3aa5c4ff0c0d3001729c0adcc7f0934d1"],upstream);
  run("git",["checkout","--detach","FETCH_HEAD"],upstream);
  const web=join(upstream,"web");
  const rust=join(web,"runner/src/lib.rs");
  // Stock playground sets stdin to io::empty(); supply bytes at the actual JVM boundary.
  replaceOnce(rust,"    source: String,\n    #[serde(default)]\n    files: Vec<SourceFile>,",
    "    source: String,\n    #[serde(default)]\n    stdin: String,\n    #[serde(default)]\n    files: Vec<SourceFile>,");
  replaceOnce(rust,"        let config = configuration(&output_id, &written, paths)\n            .main_class(&request.class_name)",
    "        let config = configuration(&output_id, &written, paths)\n            .stdin(Arc::new(Mutex::new(io::Cursor::new(request.stdin.as_bytes().to_vec()))))\n            .main_class(&request.class_name)");
  const entry=join(web,"bountyforge");mkdirSync(entry);
  cpSync(join(root,"java/index.html"),join(entry,"index.html"));
  writeFileSync(join(entry,"main.ts"),readFileSync(join(root,"java/main.ts"),"utf8").replace("__BOUNTYFORGE_PARENTS__",JSON.stringify(parents)));
  replaceOnce(join(web,"vite.config.ts"),"['playground/index.html', 'jshell/index.html']","['playground/index.html', 'jshell/index.html', 'bountyforge/index.html']");
  replaceOnce(join(web,"tsconfig.json"),'"include": ["shared", "playground", "jshell",','"include": ["shared", "playground", "jshell", "bountyforge",');
  run("npm",["ci"],web);
  run("npm",["run","install:jdks"],web);
  run("npm",["run","build:runtime"],web);
  run("npm",["run","build"],web);
  cpSync(join(web,"dist"),join(out,"ristretto"),{recursive:true});
  cpSync(rust,join(out,"ristretto","BOUNTYFORGE-modified-runner.rs"));
  console.log("Built all runtime assets in "+out);
} finally {rmSync(tmp,{recursive:true,force:true});}
