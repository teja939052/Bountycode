// Test-only, real HTTPS document. Intercepting a navigation with
// Playwright route.fulfill can assign the parent a public address space;
// Chromium then blocks its cross-origin loopback runtime iframe.
import {createServer} from "node:https";
import {readFileSync} from "node:fs";
import {once} from "node:events";

export async function startLoopbackParent(app,host,{keyPath,certPath}={}){
  const a=new URL(app),h=new URL(host);
  if([a,h].some(u=>u.protocol!=="https:"||u.hostname!=="127.0.0.1"||!u.port||u.href!==u.origin+"/")||a.origin===h.origin)
    throw Error("Harness requires distinct HTTPS loopback origins with explicit ports");
  if(!keyPath||!certPath)throw Error("Local HTTPS parent requires a test key and certificate");
  const body="<!doctype html><html><head><meta charset=\"utf-8\"><title>Isolated compiler test parent</title></head><body></body></html>";
  const server=createServer({key:readFileSync(keyPath),cert:readFileSync(certPath)},(req,res)=>{
    res.setHeader("Content-Security-Policy",`default-src 'none'; frame-src ${h.origin}; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`);
    res.setHeader("Cache-Control","no-store");
    res.setHeader("X-Content-Type-Options","nosniff");
    res.setHeader("Referrer-Policy","no-referrer");
    if(!["GET","HEAD"].includes(req.method)){res.writeHead(405);res.end();return;}
    if(req.url!=="/"){res.writeHead(404);res.end();return;}
    res.writeHead(200,{"Content-Type":"text/html; charset=utf-8","Content-Length":Buffer.byteLength(body)});
    res.end(req.method==="HEAD"?undefined:body);
  });
  const ready=once(server,"listening");
  server.listen(Number(a.port),"127.0.0.1");
  await ready;
  return async()=>{
    const closed=once(server,"close");
    server.close();
    server.closeAllConnections();
    await closed;
  };
}
