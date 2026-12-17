"""BountyCode V1 release controller. Local gate evidence is not a production approval.

Run from a local verification checkout. Provider credentials are prompted, never
persisted. No database migrations, automatic retries of writes, or force pushes.
"""
import argparse
import fcntl
import getpass
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

ACCOUNT = "788f4f6923b0b8f5e9a28c3698674c5b"
SERVICE = "srv-dcalplou01pc73dkqgsg"
REPO = "https://github.com/teja939052/Bountycode.git"
API = "https://bountycode-api.onrender.com"
SITE = "https://bountycode.pages.dev"
STAGING = "https://bountycode-staging.pages.dev"
WRANGLER = "4.173.1"
NPM = "11.21.3"
ACTIVE = {"created", "queued", "build_in_progress", "update_in_progress",
          "pre_deploy_in_progress"}
FAILED = {"build_failed", "update_failed", "canceled", "pre_deploy_failed", "deactivated"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def utc():
    return datetime.now(timezone.utc).isoformat()


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def approve(phrase):
    require(sys.stdin.isatty(), "Interactive approval required")
    require(input("Type " + phrase + " to continue: ").strip() == phrase,
            "Approval declined")


def save(path, data):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    temporary.chmod(0o600)
    temporary.replace(path)


class Journal:
    def __init__(self, directory, data):
        self.path = directory / "operations.json"
        self.data = data

    def record(self, phase, **fields):
        self.data.update(fields)
        self.data.setdefault("events", []).append({"at": utc(), "phase": phase})
        self.data["phase"] = phase
        save(self.path, self.data)
        print(phase, flush=True)


def deployment_id(row):
    value = row.get("id")
    require(isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9-]+", value),
            "Invalid provider deployment identifier")
    return value


def render_live(rows):
    deploys = [r.get("deploy", r) for r in rows]
    require(not any(d.get("status") in ACTIVE for d in deploys),
            "Render has another deployment in progress")
    live = [d for d in deploys if d.get("status") == "live"]
    require(len(live) == 1, "Cannot identify one live Render deployment")
    d = live[0]
    return {"id": deployment_id(d), "commit": d["commit"]["id"]}


def cf_live(project, name):
    d = project["canonical_deployment"]
    require(project["name"] == name
            and project["production_branch"] == ("main" if name == "bountycode" else "staging")
            and d["environment"] == "production"
            and d["latest_stage"]["status"] == "success", "Unexpected Pages target")
    return {"id": deployment_id(d),
            "commit": d["deployment_trigger"]["metadata"]["commit_hash"]}


def require_pages_policy(cfg):
    """Only the explicitly approved compiler preview may auto-build.

    The controller pushes main, never this preview branch. Reject wildcard
    patterns, extra branches, and any automatic production deployment.
    """
    require(cfg.get("production_deployments_enabled") is False,
            "Cloudflare automatic production deployment is not disabled")
    mode = cfg.get("preview_deployment_setting")
    if mode == "none":
        return
    require(mode == "custom"
            and cfg.get("preview_branch_includes") == ["release/bountyforge-integration"]
            and cfg.get("preview_branch_excludes") == [],
            "Unapproved automatic Cloudflare preview deployment policy")


def release_alignment(snapshot):
    return snapshot["render"]["commit"] == snapshot["frontend"]["commit"]


class Providers:
    def __init__(self, render_token, cloudflare_token):
        require(render_token and cloudflare_token, "Both provider tokens are required")
        self.render_token = render_token
        self.cloudflare_token = cloudflare_token
        self.client = httpx.Client(timeout=40, trust_env=False, follow_redirects=False)

    def request(self, provider, method, path, data=None):
        base, token = (
            ("https://api.render.com/v1", self.render_token) if provider == "render"
            else ("https://api.cloudflare.com/client/v4", self.cloudflare_token)
        )
        r = self.client.request(method, base + path, json=data,
                                headers={"Authorization": "Bearer " + token})
        require(200 <= r.status_code < 300,
                provider + " API rejected " + method + " (HTTP " + str(r.status_code) + ")")
        result = r.json()
        if provider == "cloudflare":
            require(result.get("success") is True, "Cloudflare API unsuccessful")
            return result["result"]
        return result

    def render(self, method="GET", suffix="", data=None):
        return self.request("render", method, "/services/" + SERVICE + suffix, data)

    def pages(self, name, method="GET", suffix="", data=None):
        require(name in ("bountycode", "bountycode-staging"), "Invalid Pages project")
        path = "/accounts/" + ACCOUNT + "/pages/projects/" + name
        return self.request("cloudflare", method, path + suffix, data)

    def snapshot(self):
        service = self.render()
        require(service["name"] == "bountycode-api" and service["branch"] == "main"
                and service["autoDeploy"] == "no"
                and service["serviceDetails"]["url"] == API, "Render configuration changed")
        prod = self.pages("bountycode")
        staging = self.pages("bountycode-staging")
        cfg = prod["source"]["config"]
        require_pages_policy(cfg)
        require(not staging.get("source"), "Staging must be direct upload")
        for p in (prod, staging):
            origin = p["deployment_configs"]["production"]["env_vars"]["API_URL"]["value"]
            require(origin.rstrip("/") == API, "Unexpected Pages upstream")
        return {"render": render_live(self.render(suffix="/deploys?limit=20")),
                "frontend": cf_live(prod, "bountycode"),
                "staging": cf_live(staging, "bountycode-staging")}

    def wait_render(self, deploy, commit, deadline=600):
        until = time.monotonic() + deadline
        while time.monotonic() < until:
            d = self.render(suffix="/deploys/" + deploy)
            require(d["commit"]["id"] == commit, "Unexpected Render commit")
            if d["status"] == "live":
                return
            require(d["status"] in ACTIVE, "Render deploy stopped: " + d["status"])
            time.sleep(5)
        raise ValueError("Render status unresolved; inspect provider, do not retry deploy")

    def upload(self, package, name, branch, commit):
        env = {k: os.environ[k] for k in ("HOME", "PATH") if k in os.environ}
        env.update(CLOUDFLARE_API_TOKEN=self.cloudflare_token,
                   CLOUDFLARE_ACCOUNT_ID=ACCOUNT, CI="true")
        # Never print credentials or retry an ambiguous upload.
        subprocess.run(["npx", "--yes", "--package=wrangler@" + WRANGLER,
                        "wrangler", "pages", "deploy", str(package / "dist"),
                        "--project-name=" + name, "--branch=" + branch,
                        "--commit-hash=" + commit, "--commit-dirty=false"],
                       cwd=package, env=env, check=True, timeout=600)


def smoke(client, base, frontend=True):
    checks = []
    if frontend:
        checks.extend([("/", 200, "text/html"), ("/login", 200, "text/html")])
    checks += [("/api/v1/health/live", 200, "application/json"),
               ("/api/v1/health/ready", 200, "application/json"),
               ("/api/v1/auth/me", 401, "application/json")]
    if not frontend:
        checks.append(("/health", 200, "application/json"))
    results = []
    for path, status, kind in checks:
        for attempt in range(3):
            start = time.monotonic()
            try:
                r = client.get(base + path, timeout=httpx.Timeout(100, connect=15))
                ok = r.status_code == status and kind in r.headers.get("content-type", "")
                observed = r.status_code
            except httpx.TransportError as exc:
                ok, observed = False, type(exc).__name__
            if ok or attempt == 2 or (isinstance(observed, int) and observed not in (502,503,504)):
                break
            time.sleep(5)
        results.append({"path": path, "expected": status, "observed": observed,
                        "pass": ok, "seconds": round(time.monotonic()-start, 3)})
        print("PASS" if ok else "FAIL", base, path, observed)
    require(all(r["pass"] for r in results), "Smoke failed: " + base)
    return results


def remote_main(root):
    require(git(root, "remote", "get-url", "origin").removesuffix(".git")
            == REPO.removesuffix(".git"), "Unexpected origin")
    line = git(root, "ls-remote", "origin", "refs/heads/main")
    sha, ref = line.split()
    require(ref == "refs/heads/main" and re.fullmatch(r"[a-f0-9]{40}", sha), "Invalid main ref")
    return sha


def verify_gate(root, run):
    from bountyops_release import inspect
    blocked, _, digest = inspect(root, run)
    require(not blocked, "Local verification blocked")
    # All source changes must be committed. The intentionally removed tracked
    # production dotenv is the only permitted worktree difference.
    require(git(root, "status", "--porcelain") in ("", "D frontend/.env.production"),
            "Unexpected source changes")
    return digest


def production_build(root, directory, commit, google_id):
    from bountyops_gate import build_result
    require(re.fullmatch(r"[a-zA-Z0-9_-]+\.apps\.googleusercontent\.com", google_id),
            "Invalid public Google OAuth client ID")
    checkout = directory / "repo"
    package = directory / "pages"
    package.mkdir(mode=0o700)
    git(root, "worktree", "add", "--detach", str(checkout), commit)
    front = checkout / "frontend"
    require((front / ".env.production").is_file(), "Missing production config")
    env = {k: os.environ[k] for k in ("HOME", "PATH") if k in os.environ}
    env.update(VITE_GOOGLE_AUTH_ENABLED="true", VITE_GOOGLE_CLIENT_ID=google_id,
               BOUNTYOPS_BUNDLE_REPORT=str(directory / "bundle-report.html"),
               BC_DIST=str(package / "dist"))
    npm = ["npx", "--yes", "--package=npm@" + NPM, "-c"]
    subprocess.run(npm + ["npm ci --ignore-scripts"], cwd=front, env=env,
                   check=True, timeout=600)
    subprocess.run(npm + ['npm run build -- --outDir "$BC_DIST" --emptyOutDir'],
                   cwd=front, env=env, check=True, timeout=600)
    require(git(checkout, "status", "--porcelain") == "", "Production build changed source")
    require(any(google_id.encode() in p.read_bytes() for p in (package/"dist").rglob("*.js")),
            "Google OAuth client ID missing from production build")
    shutil.copytree(front / "functions", package / "functions")
    require((package / "functions/api/[[path]].js").is_file(), "Pages API function missing")
    digest = build_result(package / "dist", directory / "bundle-report.html")["artifact_sha256"]
    # Hash the function inventory as well, not just the static assets.
    return package, digest, function_hash(package)


def function_hash(package):
    import hashlib
    files = {}
    for p in sorted((package / "functions").rglob("*")):
        require(not p.is_symlink(), "Symlinked Pages function")
        if p.is_file():
            files[p.relative_to(package).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    require(bool(files), "No Pages functions")
    return hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()


def verify_package(package, digest, functions):
    from bountyops_gate import build_result
    require(build_result(package / "dist")["artifact_sha256"] == digest
            and function_hash(package) == functions, "Deployment package changed")


def unchanged_production(previous, actual):
    require(previous["render"] == actual["render"]
            and previous["frontend"] == actual["frontend"], "Production changed externally")


def ship(root, run, providers, journal):
    commit = git(root, "rev-parse", "HEAD")
    gate_digest = verify_gate(root, run)
    previous = providers.snapshot()
    require(release_alignment(previous),
            "Previous production versions differ; reconcile before shipping")
    require(previous["render"]["commit"] != commit, "Candidate already live; use audit")
    main = remote_main(root)
    git(root, "merge-base", "--is-ancestor", main, commit)
    require(not git(root, "diff", "--name-only", main, commit, "--",
                    ".github/workflows", ".circleci"), "Deployment workflow changes require manual review")
    journal.record("PREFLIGHT", commit=commit, main_before=main, previous=previous,
                   local_artifact=gate_digest, database_migration=False)
    google_id = input("Public Google OAuth client ID: ").strip()
    package, digest, functions = production_build(root, journal.path.parent, commit, google_id)
    journal.record("PACKAGE_VERIFIED", artifact=digest, functions=functions)
    approve("STAGE " + commit[:8])
    verify_package(package, digest, functions)
    unchanged_production(previous, providers.snapshot())
    journal.record("STAGING_INTENT")
    providers.upload(package, "bountycode-staging", "staging", commit)
    current = providers.snapshot()
    unchanged_production(previous, current)
    require(current["staging"]["commit"] == commit
            and current["staging"]["id"] != previous["staging"]["id"], "New staging deployment not verified")
    verify_package(package, digest, functions)
    journal.record("STAGING_UPLOADED", staging=current["staging"])
    journal.record("STAGING_PASSED", staging_checks=smoke(providers.client, STAGING))
    approve("RELEASE " + commit[:8])
    require(verify_gate(root, run) == gate_digest and remote_main(root) == main,
            "Gate or main changed after staging")
    verify_package(package, digest, functions)
    current = providers.snapshot()
    unchanged_production(previous, current)
    require(current["staging"] == journal.data["staging"], "Staging changed after smoke")
    journal.record("MAIN_PROMOTION_INTENT")
    if main != commit:
        git(root, "push", "origin", commit + ":refs/heads/main")
    require(remote_main(root) == commit, "Main promotion not verified")
    journal.record("MAIN_PROMOTED")
    unchanged_production(previous, providers.snapshot())
    journal.record("BACKEND_INTENT")
    d = providers.render("POST", "/deploys", {"commitId": commit, "clearCache": "do_not_clear"})
    require(d["commit"]["id"] == commit, "Render accepted different commit")
    new_backend = {"id": deployment_id(d), "commit": commit}
    journal.record("BACKEND_REQUESTED", new_backend=new_backend)
    providers.wait_render(new_backend["id"], commit)
    require(providers.snapshot()["render"] == new_backend, "Backend ownership changed")
    journal.record("BACKEND_PASSED", backend_checks=smoke(providers.client, API, False))
    verify_package(package, digest, functions)
    current = providers.snapshot()
    require(current["render"] == new_backend and current["frontend"] == previous["frontend"],
            "Production changed before frontend deploy")
    require(remote_main(root) == commit, "Main changed during release")
    require(verify_gate(root, run) == gate_digest, "Local gate changed during release")
    require(current["staging"] == journal.data["staging"], "Staging changed during release")
    journal.record("FRONTEND_INTENT", frontend_intent=True)
    providers.upload(package, "bountycode", "main", commit)
    current = providers.snapshot()
    require(current["render"] == new_backend and current["frontend"]["commit"] == commit
            and current["frontend"]["id"] != previous["frontend"]["id"],
            "New production deployment not verified")
    journal.record("FRONTEND_UPLOADED", new_frontend=current["frontend"])
    verify_package(package, digest, functions)
    checks = smoke(providers.client, SITE)
    final = providers.snapshot()
    require(final == current and remote_main(root) == commit, "Release changed during smoke")
    journal.record("RELEASE_SMOKE_PASSED", final=final, frontend_checks=checks,
                   authenticated_journeys="NOT_VERIFIED")


def recovery_guard(data, current):
    old = data["previous"]
    require(data.get("database_migration") is False, "Database migration requires separate recovery")
    require(not data.get("recovery_started"), "Prior recovery attempt requires manual reconciliation")
    for key, field in (("render", "new_backend"), ("frontend", "new_frontend")):
        require(current[key] in [old[key], data.get(field)], "Unknown live " + key + " deployment")
    if data.get("frontend_intent") and not data.get("new_frontend"):
        raise ValueError("Frontend upload outcome ambiguous; reconcile manually")
    if any(e["phase"] == "BACKEND_INTENT" for e in data["events"]) and not data.get("new_backend"):
        raise ValueError("Backend request outcome ambiguous; reconcile manually")


def recover(providers, journal):
    data = journal.data
    old = data["previous"]
    now = providers.snapshot()
    recovery_guard(data, now)
    require(old["render"]["commit"] == old["frontend"]["commit"],
            "Previous deployment pair not aligned")
    if now["frontend"] != old["frontend"]:
        target = providers.pages("bountycode", suffix="/deployments/" + old["frontend"]["id"])
        require(deployment_id(target) == old["frontend"]["id"]
                and target["environment"] == "production"
                and target["latest_stage"]["status"] == "success"
                and target["deployment_trigger"]["metadata"]["commit_hash"] == old["frontend"]["commit"],
                "Previous Pages target not verified")
    if now["render"] != old["render"]:
        target = providers.render(suffix="/deploys/" + old["render"]["id"])
        require(deployment_id(target) == old["render"]["id"]
                and target["status"] in ("deactivated", "live")
                and target["commit"]["id"] == old["render"]["commit"],
                "Previous Render target not verified")
    # Provider rollback does not restore database contents or Git main.
    approve("NO MIGRATIONS ROLLBACK " + data["commit"][:8])
    require(providers.snapshot() == now, "Deployment changed during approval")
    journal.record("RECOVERY_INTENT", recovery_started=True)
    if now["frontend"] != old["frontend"]:
        providers.pages("bountycode", "POST", "/deployments/" + old["frontend"]["id"] + "/rollback")
        require(providers.snapshot()["frontend"] == old["frontend"], "Pages restoration not verified")
        journal.record("FRONTEND_RESTORED")
    if now["render"] != old["render"]:
        d = providers.render("POST", "/rollback", {"deployId": old["render"]["id"]})
        new_id = deployment_id(d)
        journal.record("BACKEND_RECOVERY_REQUESTED", recovery_deploy=new_id)
        providers.wait_render(new_id, old["render"]["commit"])
    final = providers.snapshot()
    require(final["render"]["commit"] == old["render"]["commit"]
            and final["frontend"] == old["frontend"], "Recovery target not verified")
    journal.record("RECOVERY_SMOKE_PASSED", recovered=final,
                   recovery_backend_checks=smoke(providers.client, API, False),
                   recovery_frontend_checks=smoke(providers.client, SITE))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["audit", "ship", "recover"])
    p.add_argument("--run", type=Path, help="Existing 15-stage evidence directory")
    p.add_argument("--journal", type=Path, help="Existing operations.json for recovery")
    args = p.parse_args()
    os.umask(0o077)
    root = Path.cwd().resolve()
    private = Path.home() / ".bountyops"
    private.mkdir(mode=0o700, exist_ok=True)
    journal = None
    providers = None
    with (private / "release-controller.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            require(not private.resolve().is_relative_to(root), "Private directory inside repository")
            require(args.mode != "ship" or args.run is not None, "ship requires --run")
            require(args.mode != "recover" or args.journal is not None, "recover requires --journal")
            if args.mode == "recover":
                path = args.journal.resolve()
                require(path.is_relative_to(private.resolve()) and path.name == "operations.json",
                        "Use an existing private release journal")
                journal = Journal(path.parent, json.loads(path.read_text()))
            else:
                directory = Path(tempfile.mkdtemp(prefix="controller-", dir=private))
                journal = Journal(directory, {"schema": 1, "created": utc(), "events": []})
            print("EVIDENCE:", journal.path)
            providers = Providers(getpass.getpass("Render API key: "),
                                  getpass.getpass("Cloudflare Pages API token: "))
            if args.mode == "audit":
                before = providers.snapshot()
                checks = {"backend": smoke(providers.client, API, False),
                          "frontend": smoke(providers.client, SITE)}
                require(providers.snapshot() == before, "Provider state changed during audit")
                aligned = release_alignment(before)
                journal.record("AUDIT_PASSED", deployments=before, checks=checks,
                               production_versions_aligned=aligned,
                               release_blockers=[] if aligned else [
                                   "Production frontend and backend commits differ"])
                if not aligned:
                    print("RELEASE BLOCKED: production versions differ; reconcile first")
            elif args.mode == "ship":
                ship(root, args.run.resolve(), providers, journal)
            else:
                recover(providers, journal)
            return 0
        except (Exception, KeyboardInterrupt) as exc:
            # A provider mutation may have succeeded despite a lost response.
            # Never issue a second mutation or automatic rollback in this handler.
            if journal:
                journal.record("STOPPED_REVIEW_REQUIRED", error_type=type(exc).__name__)
            print("STOPPED:", str(exc) if type(exc) is ValueError else type(exc).__name__,
                  file=sys.stderr)
            return 1
        finally:
            if providers:
                providers.client.close()


if __name__ == "__main__":
    sys.exit(main())
