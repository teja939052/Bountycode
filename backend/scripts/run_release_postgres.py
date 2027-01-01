"""Run release PostgreSQL gates in a disposable localhost-only Docker database.

Use a clean release worktree with backend dependencies installed. Requires
Docker and the postgres:16 image. Never uses existing database credentials.
"""
import argparse
import ipaddress
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
DEFAULT_TESTS = [
    "tests/test_e2e_core_loop.py", "tests/test_e2e_learner_journey.py",
    "tests/test_economy_honesty.py", "tests/test_qa_15min.py",
    "tests/test_rank_badge.py", "tests/test_world_complete_xp.py",
    "tests/test_vertical_slice_manual.py", "tests/test_gamification.py",
    "tests/test_independent_assessment_postgres.py",
    "tests/test_foundation_planner_postgres.py",
    "tests/test_bountyops_concurrency_postgres.py",
    "tests/test_bountyops_faults_postgres.py",
]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tests", nargs="*", help="pytest paths; defaults to current release gates")
    args = parser.parse_args()
    if any((p / ".env").exists() or (p / ".env").is_symlink() for p in (ROOT, BACKEND)):
        parser.error("Use a clean worktree without root/backend .env files")
    name = "bountycode-release-" + uuid.uuid4().hex[:12]
    password = secrets.token_hex(24)
    env = os.environ.copy()
    env["POSTGRES_PASSWORD"] = password
    url = "postgresql+asyncpg://bountyops_test:" + password + "@127.0.0.1:5432/bountycode_test"
    env["SUPABASE_DB_URL"] = url
    env["BOUNTYCODE_TEST_DATABASE_URL"] = url
    # Some existing release checks explicitly require 127.0.0.1:5432.
    # Docker fails closed if another local service occupies the port.
    started = False
    try:
        subprocess.run(["docker", "run", "-d", "--rm", "--name", name,
                        "-p", "127.0.0.1:5432:5432",
                        "-e", "POSTGRES_USER=bountyops_test",
                        "-e", "POSTGRES_DB=bountycode_test",
                        "-e", "POSTGRES_PASSWORD", "postgres:16",
                        "postgres", "-c", "cluster_name=" + name],
                       check=True, env=env, stdout=subprocess.DEVNULL)
        started = True
        address = subprocess.check_output(
            ["docker", "inspect", "--format",
             "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", name],
            text=True,
        ).strip()
        if not ipaddress.ip_address(address).is_private:
            raise RuntimeError("Disposable database must use a private container address")
        env["BOUNTYCODE_TEST_SERVER_ADDRESS"] = address
        env["BOUNTYCODE_TEST_CLUSTER_NAME"] = name
        for _ in range(60):
            probe = subprocess.run(["docker", "exec", name, "pg_isready",
                                    "-h", "127.0.0.1", "-U", "bountyops_test",
                                    "-d", "bountycode_test"], stdout=subprocess.DEVNULL)
            if probe.returncode == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError("Disposable PostgreSQL did not become ready")
        # All test transactions target the disposable database only.
        return subprocess.run([sys.executable, "-m", "pytest", "-q",
                               *(args.tests or DEFAULT_TESTS)],
                              cwd=BACKEND, env=env).returncode
    finally:
        if started:
            subprocess.run(["docker", "stop", name], check=False, stdout=subprocess.DEVNULL)

if __name__ == "__main__":
    sys.exit(main())
