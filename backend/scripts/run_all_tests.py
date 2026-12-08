"""Discover and run every backend test module in isolated Python processes.

A broken import, timeout or assertion in one module cannot hide later modules.
Run only against a dedicated loopback PostgreSQL database.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET


def validate_test_database(url):
    parsed = urlsplit(url)
    if parsed.scheme not in {"postgresql", "postgresql+asyncpg"} or parsed.hostname not in {"localhost", "127.0.0.1", "::1"} or parsed.path != "/bountycode_test":
        raise SystemExit("Refusing to run tests outside the isolated local bountycode_test database")


def discover(root, shard, count):
    files = sorted(root.rglob("test_*.py"))
    if not files:
        raise SystemExit("No backend test files discovered")
    return files[shard::count]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shard", type=int, default=0)
    parser.add_argument("--shards", type=int, default=1)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--output", type=Path, default=Path("test-evidence"))
    args = parser.parse_args()
    if not 0 <= args.shard < args.shards:
        parser.error("Invalid shard")
    validate_test_database(os.environ.get("SUPABASE_DB_URL", ""))
    if os.environ.get("APP_ENVIRONMENT", "development") == "production":
        raise SystemExit("Production environment is forbidden")
    args.output.mkdir(parents=True, exist_ok=True)
    files = discover(Path("tests"), args.shard, args.shards)
    results = []
    for file in files:
        name = "__".join(file.with_suffix("").parts)
        xml = args.output / (name + ".xml")
        log = args.output / (name + ".log")
        xml.unlink(missing_ok=True)
        start = time.monotonic()
        print("RUN", str(file), flush=True)
        try:
            with log.open("wb") as handle:
                run = subprocess.run([sys.executable, "-m", "pytest", str(file),
                                      "--tb=short", "-ra", "--junitxml", str(xml)],
                                     stdout=handle, stderr=subprocess.STDOUT, timeout=max(args.timeout, 1800) if file.name in {"test_kinetic_language_examples.py", "test_batch09_executable_examples.py"} else args.timeout)
            code = run.returncode
        except subprocess.TimeoutExpired:
            code = 124
        counts = {}
        if xml.exists():
            try:
                suites = list(ET.parse(xml).getroot().iter("testsuite"))
                counts = {key: sum(int(s.get(key, 0)) for s in suites)
                          for key in ("tests", "failures", "errors", "skipped")}
            except (ET.ParseError, ValueError):
                code = code or 2
        # A module with no executed assertions is never silently counted as passed.
        status = "passed" if code == 0 and counts.get("tests", 0) > counts.get("skipped", 0) else "failed"
        # The live staging suite is explicitly environment-dependent; report its
        # absence separately, never count it as a passed test.
        if file.name == "test_staging_smoke.py" and not os.environ.get("STAGING_API_URL") and code in {0, 5}:
            status = "external-staging-not-run"
        row = {"file": str(file), "status": status, "exit_code": code,
               "seconds": round(time.monotonic() - start, 2), **counts}
        results.append(row)
        (args.output / "summary.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(json.dumps(row), flush=True)
        if status == "failed":
            print(log.read_text(encoding="utf-8", errors="replace")[-5000:], flush=True)
    failures = [row for row in results if row["status"] == "failed"]
    print(f"Discovered {len(files)} modules in shard {args.shard}/{args.shards}; {len(failures)} failed", flush=True)
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
