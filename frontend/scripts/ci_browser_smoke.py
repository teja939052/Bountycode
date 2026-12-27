"""Headless browser smoke test against the disposable local CI stack only."""
import json
import re
from pathlib import Path
from uuid import uuid4
from playwright.sync_api import sync_playwright, TimeoutError as BrowserTimeout

ORIGIN = "http://127.0.0.1:5173"
OUT = Path("browser-test-evidence")
APP = Path("src/App.tsx")
# Parameterized routes require real fixture identifiers; they are covered in
# API integration tests and dedicated journey tests, not synthetic URLs here.
ROUTES = sorted(set(re.findall(r'<Route\s+path\s*=\s*"(/[^"]*)"', APP.read_text(encoding="utf-8"))) )
ROUTES = [path for path in ROUTES if ":" not in path and "*" not in path]
PUBLIC = ["/", "/demo/journey", "/login", "/register", "/pricing", "/terms", "/privacy"]
CRASH = re.compile(r"The app could not start|Something went wrong|Unexpected Application Error|This page crashed", re.I)


def main():
    OUT.mkdir(exist_ok=True)
    results = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        context = browser.new_context(viewport={"width": 1440,"height":900}, service_workers="block", reduced_motion="reduce")
        # The smoke job uses a fresh local backend and can never submit student
        # data or payments to external production hosts.
        context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(ORIGIN + "/") or route.request.url.startswith(("data:", "blob:")) else route.abort())
        page = context.new_page()
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        def record(path, mode, failure=None):
            row = {"path":path,"mode":mode,"pass":failure is None,"failure":failure}
            results.append(row)
            print(json.dumps(row), flush=True)
            (OUT / "summary.json").write_text(json.dumps(results,indent=2),encoding="utf-8")
            if failure:
                try:
                    page.screenshot(path=OUT / (str(len(results)) + ".png"), timeout=4000)
                except Exception:
                    pass
        def visit(path, mode):
            errors.clear()
            try:
                response = page.goto(ORIGIN + path, wait_until="domcontentloaded", timeout=25000)
                assert response and response.ok, f"Navigation status {response.status if response else 'none'}"
                page.wait_for_function("""() => {
                  const root=document.getElementById('root');
                  if(!root)return false;
                  const text=root.innerText.trim();
                  return text.length>5 && !text.startsWith('Loading BountyCode');
                }""", timeout=20000)
                # Catch delayed dynamic-import errors as well as immediate crashes.
                page.wait_for_timeout(700)
                text = page.locator("#root").inner_text(timeout=5000)
                assert not page.url.startswith(ORIGIN + "/crash/"), "Unexpected recovery arcade redirect"
                assert not CRASH.search(text), "Rendered crash boundary"
                assert not errors, "Uncaught JS: " + "; ".join(errors)[:500]
                if mode=="anonymous" and path in {"/dashboard","/admin","/prepare"}:
                    assert page.url.startswith(ORIGIN+"/login"), "Protected route did not redirect to login"
                record(path,mode)
            except Exception as e:
                record(path,mode,str(e)[:1000])
        for path in PUBLIC + ["/dashboard","/admin","/prepare"]:
            visit(path,"anonymous")
        try:
            page.goto(ORIGIN + "/crash/", wait_until="domcontentloaded")
            page.locator("#play").click(timeout=10000)
            assert page.locator("canvas").count() == 1
            record("/crash/","standalone")
        except Exception as e:
            record("/crash/","standalone",str(e)[:1000])
        email="ci-"+uuid4().hex[:12]+"@example.com"
        try:
            response=context.request.post(ORIGIN+"/api/v1/auth/register",data={"email":email,"name":"CI Learner","password":"CiSmoke@12345"},timeout=20000)
            assert response.ok, "Registration failed: "+str(response.status)
            me=context.request.get(ORIGIN+"/api/v1/auth/me",timeout=15000)
            assert me.ok, "Session verification failed: "+str(me.status)
            # Setup an actual preparation target where the current API permits
            # it; never fake authorization or intercept API responses.
            for path in ROUTES:
                visit(path,"student")
            admin=context.request.get(ORIGIN+"/api/v1/analytics/admin/users",timeout=15000)
            assert admin.status in {401,403}, "Ordinary student accessed admin directory"
            record("/api/v1/analytics/admin/users","student")
        except Exception as e:
            record("authenticated-route-sweep","student",str(e)[:1000])
        browser.close()
    return int(any(not row["pass"] for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
