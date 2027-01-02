import test from "node:test";
import assert from "node:assert/strict";
import {mkdtempSync,readFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {execFileSync} from "node:child_process";
import {createServer} from "node:net";
import {request} from "node:https";
import {startLoopbackParent} from "./loopback-parent.mjs";

test("loopback test parent is a real HTTPS socket, restricted to the exact runtime origin",async()=>{
  const dir=mkdtempSync(join(tmpdir(),"bountyforge-parent-"));
  let close;
  try{
    const keyPath=join(dir,"key.pem"),certPath=join(dir,"cert.pem");
    execFileSync("openssl",["req","-x509","-newkey","rsa:2048","-sha256","-days","1","-nodes","-subj","/CN=127.0.0.1","-addext","subjectAltName=IP:127.0.0.1","-keyout",keyPath,"-out",certPath],{stdio:"ignore"});
    const probe=createServer();
    await new Promise(resolve=>probe.listen(0,"127.0.0.1",resolve));
    const port=probe.address().port;
    await new Promise(resolve=>probe.close(resolve));
    const app="https://127.0.0.1:"+port;
    const host="https://127.0.0.1:"+(port===9443?9444:9443);
    const tls={keyPath,certPath};
    for(const [a,h] of [[app,app],[app,"https://example.com:9443"],["http://127.0.0.1:8443",host],[app+"/secret",host]])
      await assert.rejects(startLoopbackParent(a,h,tls),/distinct HTTPS loopback/);
    await assert.rejects(startLoopbackParent(app,host),/test key and certificate/);
    close=await startLoopbackParent(app,host,tls);
    // Trust just our test certificate; do not disable TLS validation.
    const get=(path="/",method="GET")=>new Promise((resolve,reject)=>{
      const req=request(app+path,{method,ca:readFileSync(certPath),agent:false},res=>{
        const chunks=[];
        const address=res.socket.remoteAddress,remotePort=res.socket.remotePort,authorized=res.socket.authorized;
        res.on("data",b=>chunks.push(b));
        res.on("end",()=>resolve({status:res.statusCode,headers:res.headers,body:Buffer.concat(chunks).toString(),address,remotePort,authorized}));
      });
      req.on("error",reject);req.end();
    });
    const page=await get();
    assert.equal(page.status,200);
    assert.equal(page.authorized,true);
    assert.equal(page.address,"127.0.0.1");
    assert.equal(page.remotePort,port);
    assert.match(page.body,/Isolated compiler test parent/);
    assert.equal(page.headers["content-security-policy"],`default-src 'none'; frame-src ${host}; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`);
    assert.equal(page.headers["cache-control"],"no-store");
    assert.equal((await get("/","HEAD")).body,"");
    assert.equal((await get("/runtime-inventory.json")).status,404);
    assert.equal((await get("/","POST")).status,405);
    await close();close=undefined;
    await assert.rejects(get(),/ECONNREFUSED/);
  }finally{
    if(close)await close();
    rmSync(dir,{recursive:true,force:true});
  }
});
