"""Run release PostgreSQL gates against a newly created localhost-only database.

Default: Docker postgres:16. Opt-in --native: locally installed PostgreSQL
initdb, pg_ctl and psql on PATH, running as an unprivileged user. Both modes
require a clean worktree with dependencies; neither uses existing credentials.
"""
import argparse
import ipaddress
import os
from pathlib import Path
import secrets
import shlex
import shutil
import tempfile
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

def run_native(name, password, env, tests):
    """Create a private database with a fresh data directory and password.

    Use the same release-fixture identity as Docker. Admin commands authenticate
    with the fresh password and verify the random cluster identity before writes.
    """
    binaries = {tool: shutil.which(tool) for tool in ("initdb", "pg_ctl", "psql")}
    if not all(binaries.values()):
        raise RuntimeError("--native requires initdb, pg_ctl and psql on PATH")
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        raise RuntimeError("--native must run as an unprivileged user")
    # Prevent inherited libpq options from redirecting bootstrap commands.
    admin_env = {key: value for key, value in env.items() if not key.startswith("PG")}
    with tempfile.TemporaryDirectory(prefix="bountycode-pg-") as directory:
        base = Path(directory)
        data = base / "data"
        password_file = base / "password"
        password_file.write_text(password + "\n", encoding="utf-8")
        password_file.chmod(0o600)
        subprocess.run([binaries["initdb"], "-D", str(data), "--no-locale",
                        "--encoding=UTF8", "--username=bountyops_test",
                        "--auth-host=scram-sha-256", "--auth-local=scram-sha-256",
                        "--pwfile=" + str(password_file)], check=True, env=admin_env,
                       stdout=subprocess.DEVNULL)
        password_file.unlink()
        options = shlex.join(["-c", "listen_addresses=127.0.0.1", "-c", "port=5432",
                              "-c", "cluster_name=" + name, "-c",
                              "unix_socket_directories="])
        try:
            log = base / "server.log"
            try:
                subprocess.run([binaries["pg_ctl"], "-D", str(data), "-w", "-t", "30",
                                "-l", str(log), "-o", options, "start"],
                               check=True, env=admin_env)
            except subprocess.CalledProcessError:
                if log.exists():
                    print(log.read_text(encoding="utf-8", errors="replace")[-6000:], file=sys.stderr)
                raise
            psql = [binaries["psql"], "-X", "-h", "127.0.0.1", "-p", "5432", "-U",
                    "bountyops_test", "-d", "postgres", "-v", "ON_ERROR_STOP=1"]
            psql_env = {**admin_env, "PGPASSWORD": password, "PGCONNECT_TIMEOUT": "5"}
            actual = subprocess.check_output(
                [*psql, "-Atc", "SELECT current_setting('cluster_name')"],
                env=psql_env, text=True).strip()
            if actual != name:
                raise RuntimeError("Refusing bootstrap: cluster identity mismatch")
            subprocess.run([*psql, "-c", "CREATE DATABASE bountycode_test"], check=True,
                           env=psql_env, stdout=subprocess.DEVNULL)
            env["BOUNTYCODE_TEST_SERVER_ADDRESS"] = "127.0.0.1"
            env["BOUNTYCODE_TEST_CLUSTER_NAME"] = name
            return subprocess.run([sys.executable, "-m", "pytest", "-q", *tests],
                                  cwd=BACKEND, env=env).returncode
        finally:
            # A failed start can still leave a process; only stop our data directory.
            if (data / "postmaster.pid").exists():
                subprocess.run([binaries["pg_ctl"], "-D", str(data), "-w", "-t", "30",
                                "-m", "immediate", "stop"], check=True, env=admin_env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tests", nargs="*", help="pytest paths; defaults to current release gates")
    parser.add_argument("--native", action="store_true", help="use a fresh local PostgreSQL cluster instead of Docker")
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
    if args.native:
        if not args.tests:
            parser.error("--native requires explicit test paths; Docker remains the default release gate")
        return run_native(name, password, env, args.tests)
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
