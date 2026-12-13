"""Actual runner origin/CSP certification. Synthetic app pages contain no user credentials."""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

PROBE = r"""
(async () => {
  const result = {};
  const denies = f => {try { f(); return false; } catch(e) {return e.name === 'SecurityError';}};
  result.parentDomBlocked = denies(() => parent.document.body);
  result.parentStorageBlocked = denies(() => parent.localStorage.getItem('bf-test'));
  try { new Function('return 42')(); result.evalBlocked = false; }
  catch(e) { result.evalBlocked = e.name === 'EvalError'; }
  const emptyWasm = Uint8Array.from([0,97,115,109,1,0,0,0]);
  try { await WebAssembly.compile(emptyWasm); result.wasmAllowed = true; }
  catch(e) { result.wasmAllowed = false; }
  const fetchOk = async url => {try {return (await fetch(url)).ok;} catch(e){return false;}};
  result.selfAllowed = await fetchOk(location.origin+'/bountyforge/__bf_security_control');
  result.appBlocked = !(await fetchOk(parentOrigin+'/__bf_security_canary'));
  result.thirdPartyBlocked = !(await fetchOk('https://bf-external.invalid/__bf_security_canary'));
  const source = 'onmessage=async e=>{const ok=async u=>{try{return (await fetch(u)).ok}catch{return false}};postMessage({selfAllowed:await ok(e.data.self),appBlocked:!(await ok(e.data.app)),thirdPartyBlocked:!(await ok(e.data.external)),noDom:typeof document==="undefined",noStorage:typeof localStorage==="undefined"})}';
  const url = URL.createObjectURL(new Blob([source],{type:'text/javascript'}));
  try{
    result.worker=await new Promise((resolve,reject)=>{
      const w=new Worker(url,{type:'module'});
      const finish=(error,value)=>{clearTimeout(timer);w.terminate();error?reject(error):resolve(value);};
      const timer=setTimeout(()=>finish(new Error('worker probe timeout')),10000);
      w.onerror=()=>finish(new Error('worker probe error'));
      w.onmessage=e=>finish(null,e.data);
      w.postMessage({self:location.origin+'/bountyforge/__bf_security_control',app:parentOrigin+'/__bf_security_canary',external:'https://bf-external.invalid/__bf_security_canary'});
    });
  } catch(e) {result.workerError=String(e);}
  finally {URL.revokeObjectURL(url);}
  window.__bfSecurityResult=result;
})().catch(e=>{window.__bfSecurityResult={error:String(e)}});
"""
PARENT = """<!doctype html><title>Synthetic certification parent</title><body></body>"""
FRAME = r"""({url,host})=>new Promise(resolve=>{
  let ready=false;
  const f=document.createElement('iframe');f.sandbox.add('allow-scripts','allow-same-origin');
  f.src=url;
  const receive=e=>{if(e.source===f.contentWindow&&e.origin===host&&e.data?.protocol==='bountyforge-v1'&&e.data.type==='ready'){ready=true;finish();}};
  const hello=()=>f.contentWindow?.postMessage({protocol:'bountyforge-v1',type:'hello'},host);
  const finish=()=>{clearInterval(retry);clearTimeout(timer);removeEventListener('message',receive);resolve(ready);};
  addEventListener('message',receive);f.onload=hello;
  const retry=setInterval(hello,300),timer=setTimeout(finish,8000);
  document.body.append(f);
})"""

def origin(value):
    u=urlsplit(value)
    if u.scheme!="https" or not u.hostname or u.username or u.password or u.path not in ("","/") or u.query or u.fragment:
        raise ValueError("Expected exact HTTPS origin")
    return "https://"+u.netloc

def check_csp(headers, app):
    policy=headers.get("content-security-policy","")
    d={}
    for part in policy.split(";"):
        fields=part.split()
        if fields:
            if fields[0] in d: raise AssertionError("Duplicate CSP directive")
            d[fields[0]]=set(fields[1:])
    required={"default-src":{"'none'"},"script-src":{"'self'","'wasm-unsafe-eval'"},
              "connect-src":{"'self'"},"worker-src":{"'self'","blob:"},
              "object-src":{"'none'"},"form-action":{"'none'"},"base-uri":{"'none'"},
              "frame-src":{"'self'"}}
    for key,values in required.items():
        assert d.get(key)==values, "Unexpected CSP "+key
    ancestors=d.get("frame-ancestors",set())
    assert app in ancestors, "Certification requires an explicit authorized application origin"
    assert ancestors and all(x.startswith("https://") and "*" not in x and origin(x)==x for x in ancestors), "Non-exact frame ancestor allowlist"
    assert "https://bf-untrusted.invalid" not in ancestors
    assert headers.get("x-content-type-options","").lower()=="nosniff"
    assert headers.get("referrer-policy","").lower()=="no-referrer"
    return policy

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("app");parser.add_argument("host")
    parser.add_argument("--browser",choices=["chromium","firefox","webkit"],default="chromium")
    parser.add_argument("--report",required=True)
    parser.add_argument("--ignore-certificate-errors",action="store_true",help="Local staging only")
    parser.add_argument("--executable-path")
    args=parser.parse_args()
    app,host=origin(args.app),origin(args.host)
    assert app!=host and urlsplit(app).hostname!=urlsplit(host).hostname,"Distinct application and runner hostnames required"
    unauthorized="https://bf-untrusted.invalid"
    assert app!=unauthorized and host!=unauthorized
    evidence=[]
    report={"schema":1,"scope":"actual-runner-browser-policy","app":app,"host":host,"browser":args.browser,"ignoreCertificateErrors":args.ignore_certificate_errors,"complete":False,"evidence":evidence}
    def save():
        target=Path(args.report);tmp=target.with_suffix(target.suffix+".tmp")
        tmp.write_text(json.dumps(report,indent=2),encoding="utf8");tmp.replace(target)
    def record(label,fn):
        try:
            details=fn()
            evidence.append({"label":label,"pass":True,"details":details})
        except Exception as e:
            evidence.append({"label":label,"pass":False,"error":str(e)})
        save()
    with sync_playwright() as pw:
        options={"headless":True}
        if args.executable_path:options["executable_path"]=args.executable_path
        browser=getattr(pw,args.browser).launch(**options)
        context=browser.new_context(ignore_https_errors=args.ignore_certificate_errors,service_workers="block")
        canary_requests=[]
        def route(r):
            url=r.request.url
            if url in (app+"/",unauthorized+"/"):
                r.fulfill(status=200,content_type="text/html",body=PARENT)
            elif url==host+"/bountyforge/__bf_security_probe.js":
                r.fulfill(status=200,content_type="text/javascript",body="const parentOrigin="+json.dumps(app)+";\n"+PROBE)
            elif url==host+"/bountyforge/__bf_security_control":
                r.fulfill(status=200,content_type="text/plain",body="control")
            elif "/__bf_security_canary" in url:
                canary_requests.append(url)
                # If CSP fails, this succeeds without actually contacting an external server.
                r.fulfill(status=200,content_type="text/plain",headers={"access-control-allow-origin":"*"},body="canary")
            elif url.startswith(host+"/"):
                r.continue_()
            else:
                r.abort()
        context.route("**/*",route)
        try:
            inventory=context.request.get(host+"/runtime-inventory.json",timeout=15000)
            assert inventory.ok,"Missing runtime inventory"
            report["inventorySha256"]=hashlib.sha256(inventory.body()).hexdigest()
            for lane,path in [("native","/bountyforge/index.html"),("java","/ristretto/bountyforge/index.html")]:
                url=host+path
                def policy():
                    response=context.request.get(url,timeout=15000,max_redirects=0)
                    assert response.status==200,"Runner entrypoint did not return 200"
                    return {"csp":check_csp(response.headers,app)}
                record(lane+":strict headers",policy)
                def positive():
                    page=context.new_page()
                    try:
                        page.goto(app+"/",timeout=15000)
                        page.evaluate("localStorage.setItem('bf-test','synthetic-secret')")
                        assert page.evaluate(FRAME,{"url":url,"host":host}),"Authorized runtime did not handshake"
                        frame=next(f for f in page.frames if f.url==url)
                        before=len(canary_requests)
                        frame.add_script_tag(url=host+"/bountyforge/__bf_security_probe.js")
                        frame.wait_for_function("window.__bfSecurityResult !== undefined",timeout=20000)
                        result=frame.evaluate("window.__bfSecurityResult")
                        assert not result.get("error") and not result.get("workerError"),str(result)
                        for k in ("parentDomBlocked","parentStorageBlocked","evalBlocked","wasmAllowed","selfAllowed","appBlocked","thirdPartyBlocked"):
                            assert result.get(k) is True,k+": "+str(result)
                        for k in ("selfAllowed","appBlocked","thirdPartyBlocked","noDom","noStorage"):
                            assert result.get("worker",{}).get(k) is True,"worker "+k+": "+str(result)
                        assert len(canary_requests)==before,"Outbound canary request escaped CSP"
                        return result
                    finally:page.close()
                record(lane+":authorized frame and worker isolation",positive)
                def negative():
                    page=context.new_page()
                    try:
                        page.goto(unauthorized+"/",timeout=15000)
                        assert not page.evaluate(FRAME,{"url":url,"host":host}),"Untrusted parent received ready"
                        children=[f for f in page.frames if f!=page.main_frame]
                        assert children,"No frame navigation to test"
                        observed=[]
                        for child in children:
                            try:observed.append({"url":child.url,"origin":child.evaluate("location.origin")})
                            except Exception as e:observed.append({"url":child.url,"error":str(e)})
                        # Do not count absence of a handshake alone as proof of CSP.
                        assert any("origin" in item and item["origin"]!=host for item in observed) and not any(item.get("origin")==host for item in observed),"No positive evidence of blocked frame navigation: "+str(observed)
                        return observed
                    finally:page.close()
                record(lane+":untrusted frame blocked",negative)
            report["complete"]=True
            save()
        finally:browser.close()
    return 0 if report["complete"] and len(evidence)==6 and all(x["pass"] for x in evidence) else 1
if __name__=="__main__":
    sys.exit(main())
