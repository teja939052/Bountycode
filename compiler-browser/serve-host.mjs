// Local staging / portable static HTTP service. No code is ever executed on this server.
import {createServer as http} from "node:http";
import {createServer as https} from "node:https";
import {createReadStream,readFileSync,statSync,realpathSync} from "node:fs";
import {resolve,extname,sep,dirname} from "node:path";
import {fileURLToPath} from "node:url";
const root=realpathSync(resolve(process.env.BOUNTYFORGE_ROOT||dirname(fileURLToPath(import.meta.url))));
const policy=JSON.parse(readFileSync(resolve(root,"host-policy.json"),"utf8"));
const types={".html":"text/html; charset=utf-8",".js":"text/javascript; charset=utf-8",".mjs":"text/javascript; charset=utf-8",".wasm":"application/wasm",".json":"application/json",".css":"text/css; charset=utf-8",".txt":"text/plain; charset=utf-8",".rs":"text/plain; charset=utf-8",".zip":"application/zip",".tar":"application/x-tar"};
const rootAssets=new Set(["/runtime-inventory.json","/host-policy.json","/runtime-register.mjs","/runtime-service-worker.js"]);
const handle=(req,res)=>{
  res.setHeader("Content-Security-Policy",policy.csp);
  res.setHeader("X-Content-Type-Options","nosniff");
  res.setHeader("Referrer-Policy","no-referrer");
  res.setHeader("Cross-Origin-Resource-Policy","same-origin");
  res.setHeader("Permissions-Policy","camera=(), microphone=(), geolocation=(), payment=()");
  if(!["GET","HEAD"].includes(req.method)){res.writeHead(405);res.end();return;}
  let file;
  try{
    const path=decodeURIComponent(new URL(req.url,"http://localhost").pathname);
    if(!path.startsWith("/bountyforge/")&&!path.startsWith("/ristretto/")&&!rootAssets.has(path)){res.writeHead(404);res.end();return;}
    // Decode before checking segments: encoded slashes must not allow an
    // approved URL prefix to escape into another package directory.
    if(path.includes("\\")||path.split("/").some(s=>s===".."||s==="."))throw Error("not found");
    const entry=path==="/bountyforge/"||path==="/ristretto/bountyforge/"?path+"index.html":path;
    file=realpathSync(resolve(root,"."+entry));
    const allowedFile=rootAssets.has(path)?file===resolve(root,"."+path):
      file.startsWith(resolve(root,path.startsWith("/bountyforge/")?"bountyforge":"ristretto")+sep);
    if(!allowedFile||!file.startsWith(root+sep)||!statSync(file).isFile()) throw Error("not found");
  }catch{res.writeHead(404);res.end();return;}
  const stat=statSync(file);
  res.setHeader("Content-Type",types[extname(file)]||"application/octet-stream");
  res.setHeader("Content-Length",stat.size);
  // Fixed-version vendor paths may be updated by a later release; require revalidation.
  // Upstream Java digest-prefixed files can be immutable.
  const immutable=/\/runtime\/[a-f0-9]{16}-/.test(file);
  res.setHeader("Cache-Control",immutable?"public, max-age=31536000, immutable":/\.(html|mjs|js|json)$/.test(file)?"no-cache":"public, max-age=86400");
  const etag='"'+stat.size.toString(16)+'-'+Math.trunc(stat.mtimeMs).toString(16)+'"';
  res.setHeader("ETag",etag);
  if(req.headers["if-none-match"]===etag){res.removeHeader("Content-Length");res.writeHead(304);res.end();return;}
  res.writeHead(200);
  if(req.method==="HEAD"){res.end();return;}
  const stream=createReadStream(file);
  stream.on("error",()=>res.destroy());
  stream.pipe(res);
};
const key=process.env.TLS_KEY,cert=process.env.TLS_CERT;
if(Boolean(key)!==Boolean(cert))throw Error("Both TLS_KEY and TLS_CERT are required for direct HTTPS.");
const server=key?https({key:readFileSync(key),cert:readFileSync(cert)},handle):http(handle);
server.listen(Number(process.env.PORT||8080),process.env.HOST||"0.0.0.0",()=>console.log("BountyForge static host ready"));
