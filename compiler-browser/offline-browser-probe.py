"""Offline reference probe. NOT a certification of BrowserCC/Pyodide/Ristretto.
Requires Python playwright, Chromium and clang/clang++ with wasm-ld."""
from pathlib import Path
import base64
import json
import shutil
import subprocess
import tempfile
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parent
results = []
with tempfile.TemporaryDirectory() as directory:
    tmp = Path(directory)
    for lang, compiler, source in [
        ("c", "clang", "int sum(int a,int b){return a+b;}"),
        ("cpp", "clang++", 'extern "C" int sum(int a,int b){return a+b;}'),
    ]:
        path = tmp / (lang + (".c" if lang == "c" else ".cpp"))
        path.write_text(source)
        subprocess.run([compiler, "--target=wasm32", "-O2", "-nostdlib",
            "-Wl,--no-entry", "-Wl,--export=sum", str(path),
            "-o", str(tmp / (lang + ".wasm"))], check=True, timeout=30)
    with sync_playwright() as playwright:
        executable = shutil.which("chromium") or shutil.which("google-chrome")
        browser = playwright.chromium.launch(**({"executable_path": executable} if executable else {}))
        page = browser.new_page()

        def test(name, expression, argument=None):
            try:
                assert page.evaluate(expression, argument) is True
                results.append({"test": name, "status": "PASS"})
            except Exception as error:
                results.append({"test": name, "status": "FAIL", "detail": str(error)})

        for lang in ("c", "cpp"):
            binary = base64.b64encode((tmp / (lang + ".wasm")).read_bytes()).decode()
            test(lang + " precompiled WASM", """async b64=>{
                const {instance}=await WebAssembly.instantiate(Uint8Array.from(atob(b64),x=>x.charCodeAt(0)));
                return instance.exports.sum(20,22)===42;
            }""", binary)
            test(lang + " precompiled WASM in worker", """b64=>new Promise(resolve=>{
                const code='onmessage=async e=>{const {instance}=await WebAssembly.instantiate(Uint8Array.from(atob(e.data),x=>x.charCodeAt(0)));postMessage(instance.exports.sum(20,22))}';
                const url=URL.createObjectURL(new Blob([code],{type:'text/javascript'}));const w=new Worker(url);
                const finish=v=>{clearTimeout(t);w.terminate();URL.revokeObjectURL(url);resolve(v)};
                const t=setTimeout(()=>finish(false),2000);w.onmessage=e=>finish(e.data===42);w.onerror=()=>finish(false);w.postMessage(b64);
            })""", binary)
        test("worker cancellation", """()=>new Promise(resolve=>{
            const u=URL.createObjectURL(new Blob(['onmessage=()=>{postMessage("started");while(true){}}'],{type:'text/javascript'}));
            const w=new Worker(u);const t=setTimeout(()=>{w.terminate();URL.revokeObjectURL(u);resolve(false)},3000);
            w.onmessage=e=>{w.terminate();clearTimeout(t);URL.revokeObjectURL(u);setTimeout(()=>resolve(e.data==="started"),30)};w.postMessage(1)
        })""")
        test("worker has no DOM or localStorage", """()=>new Promise(resolve=>{
            const u=URL.createObjectURL(new Blob(['postMessage(typeof document==="undefined" && typeof localStorage==="undefined")'],{type:'text/javascript'}));
            const w=new Worker(u);const finish=v=>{clearTimeout(t);w.terminate();URL.revokeObjectURL(u);resolve(v)};
            const t=setTimeout(()=>finish(false),2000);w.onmessage=e=>finish(e.data===true);w.onerror=()=>finish(false);
        })""")
        # Baseline module worker probe separates environment policy from the real runtime.
        module_worker = page.evaluate("""()=>new Promise(resolve=>{
            const u=URL.createObjectURL(new Blob(['postMessage(42)'],{type:'text/javascript'}));
            const w=new Worker(u,{type:'module'});const finish=v=>{clearTimeout(t);w.terminate();URL.revokeObjectURL(u);resolve(v)};
            const t=setTimeout(()=>finish(false),2000);w.onmessage=e=>finish(e.data===42);w.onerror=()=>finish(false);
        })""")
        if not module_worker:
            results.append({"test":"module worker baseline","status":"BLOCKED",
                "detail":"Even trivial module workers fail in this browser environment."})
        else:
            results.append({"test":"module worker baseline","status":"PASS"})
        browser.close()
print(json.dumps({"scope":"offline primitives only; no browser-side source compilation tested", "results":results},indent=2))
raise SystemExit(any(r["status"]!="PASS" for r in results))
