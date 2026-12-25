import base64
import hashlib
import os
import platform
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from bountyops_execution import Limits
from bountyops_sandbox import (
    BWRAP, CandidateSandbox, SandboxResult, SYSCALLS, _argv, _filter, _runtime,
    _ENV_PROBE,
)


class SandboxPolicyTests(unittest.TestCase):
    def test_probe_requires_sandbox_local_environment_values(self):
        expected = dict(HOME="/work", TMPDIR="/work", PWD="/work",
                        PATH="/usr/bin", LANG="C", LC_ALL="C")
        for env in (expected, dict(expected, LC_CTYPE="C.UTF-8")):
            exec(_ENV_PROBE, {"os": SimpleNamespace(environ=env)})
        for env in (dict(expected, PWD="/home/secret"),
                    dict(expected, RENDER_API_KEY="fake"),
                    dict(expected, HOME="/root"),
                    dict(expected, PATH="/host/bin"),
                    dict(expected, LC_CTYPE="bad"),
                    {key: value for key, value in expected.items() if key != "PWD"}):
            with self.subTest(env=env), self.assertRaises(AssertionError):
                exec(_ENV_PROBE, {"os": SimpleNamespace(environ=env)})

    def test_bubblewrap_sets_pwd_to_sandbox_directory(self):
        args = _argv(("/usr/bin/python3.12", "/usr/lib/python3.12"), 7, "pass", Limits())
        env = {args[i+1]: args[i+2] for i, x in enumerate(args) if x == "--setenv"}
        self.assertEqual(env["PWD"], "/work")

    def test_disabled_by_default_no_probe_or_execution(self):
        sandbox = CandidateSandbox()
        with patch.object(sandbox, "_execute") as execute:
            self.assertEqual(sandbox.probe().status, "BLOCKED")
            self.assertEqual(sandbox.run("print(1)").status, "BLOCKED")
            execute.assert_not_called()

    def test_invalid_configuration_rejected(self):
        for kwargs in ({"enabled": "true"}, {"limits": {}}, {"enabled": 1}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                CandidateSandbox(**kwargs)

    def test_invalid_sources_never_probed(self):
        sandbox = CandidateSandbox(enabled=True)
        with patch.object(sandbox, "probe") as probe:
            for source in (None, 1, b"pass", "", "\x00", "a"*32769, "\ud800"):
                self.assertEqual(sandbox.run(source).status, "BLOCKED")
            probe.assert_not_called()

    def test_failed_probe_never_executes_candidate(self):
        sandbox = CandidateSandbox(enabled=True)
        with patch.object(sandbox, "_execute", return_value=SandboxResult("FAILED")) as execute:
            self.assertEqual(sandbox.run("print('candidate')").status, "BLOCKED")
            self.assertEqual(execute.call_count, 1)
            self.assertNotIn("candidate", execute.call_args.args[0])

    def test_probe_requires_exact_marker_and_success(self):
        marker = b"BOUNTYOPS_ISOLATION_PROBE_OK\n"
        sandbox = CandidateSandbox(enabled=True)
        for result in (
            SandboxResult("FAILED", marker, returncode=1),
            SandboxResult("EXECUTED", marker, returncode=1),
            SandboxResult("EXECUTED", marker + b"x", returncode=0),
            SandboxResult("EXECUTED", marker, b"warning", 0),
            SandboxResult("TIMED_OUT", marker, returncode=0),
        ):
            with self.subTest(result=result), patch.object(sandbox, "_execute", return_value=result):
                self.assertEqual(sandbox.probe().status, "UNAVAILABLE")

    def test_fresh_probe_precedes_each_run(self):
        sandbox = CandidateSandbox(enabled=True)
        marker = SandboxResult("EXECUTED", b"BOUNTYOPS_ISOLATION_PROBE_OK\n", returncode=0)
        output = SandboxResult("EXECUTED", b"answer", returncode=0)
        with patch.object(sandbox, "_execute", side_effect=[marker, output, marker, output]) as run:
            self.assertEqual(sandbox.run("print(1)"), output)
            self.assertEqual(sandbox.run("print(2)"), output)
            self.assertEqual(run.call_count, 4)
            self.assertEqual(run.call_args_list[1].args[0], "print(1)")
            self.assertEqual(run.call_args_list[3].args[0], "print(2)")

    def test_candidate_exit_not_authority_pass(self):
        sandbox = CandidateSandbox(enabled=True)
        with patch.object(sandbox, "_execute", side_effect=[
            SandboxResult("EXECUTED", b"BOUNTYOPS_ISOLATION_PROBE_OK\n", returncode=0),
            SandboxResult("EXECUTED", b"PASS", returncode=0),
        ]):
            self.assertEqual(sandbox.run("print('PASS')").status, "EXECUTED")

    def test_probe_limits_independent_of_candidate(self):
        sandbox = CandidateSandbox(enabled=True, limits=Limits(wall_seconds=.1))
        with patch.object(sandbox, "_execute", return_value=SandboxResult("FAILED")) as execute:
            sandbox.probe()
            self.assertEqual(execute.call_args.args[1], Limits())

    def test_required_namespace_flags_and_no_fallback(self):
        args = _argv(("/usr/bin/python3.12", "/usr/lib/python3.12"), 7, "pass", Limits())
        self.assertEqual(args[0], BWRAP)
        for flag in ("--unshare-user", "--unshare-pid", "--unshare-net",
                     "--unshare-ipc", "--unshare-uts", "--disable-userns",
                     "--die-with-parent", "--new-session", "--clearenv",
                     "--cap-drop", "--remount-ro", "--seccomp"):
            self.assertIn(flag, args)
        for flag in ("--share-net", "--unshare-user-try", "--not-a-security-boundary", "--as-pid-1",
                     "--bind", "--dev-bind", "--proc", "--dev"):
            self.assertNotIn(flag, args)

    def test_only_system_runtime_mounted(self):
        args = _argv(("/usr/bin/python3.12", "/usr/lib/python3.12"), 7, "pass", Limits())
        mounts = [(args[i+1],args[i+2]) for i,x in enumerate(args) if x == "--ro-bind"]
        self.assertEqual(len(mounts), 4)
        self.assertEqual([dest for _,dest in mounts],
                         ["/usr/bin/python3", "/usr/lib/python3.12",
                          "/usr/lib/x86_64-linux-gnu", "/lib64/ld-linux-x86-64.so.2"])
        self.assertEqual(args[args.index("--size")+1], str(8*1024*1024))

    def test_source_is_data_after_command_separator(self):
        source = "--share-net; print(1)"
        args = _argv(("/usr/bin/python3.12", "/usr/lib/python3.12"), 7, source, Limits())
        self.assertEqual(args[-1], source)
        self.assertGreater(args.index(source), args.index("--"))

    def test_syscall_policy_excludes_dangerous_operations(self):
        for call in ("socket", "socketpair", "clone", "clone3", "fork", "vfork",
                     "mount", "unshare", "setns", "ptrace", "bpf", "keyctl",
                     "io_uring_setup", "process_vm_readv", "process_vm_writev",
                     "kill", "tkill", "tgkill", "pidfd_send_signal"):
            self.assertNotIn(call, SYSCALLS)

    def test_pid_namespace_reaper_can_wait(self):
        self.assertIn("wait4", SYSCALLS)

    def test_missing_runtime_fails_closed(self):
        sandbox = CandidateSandbox(enabled=True)
        with patch("bountyops_sandbox._runtime", side_effect=RuntimeError), \
                patch("bountyops_sandbox.subprocess.Popen") as spawn:
            self.assertEqual(sandbox.run("print(1)").status, "BLOCKED")
            spawn.assert_not_called()

    def test_filter_failure_prevents_spawn(self):
        sandbox = CandidateSandbox(enabled=True)
        with patch("bountyops_sandbox._runtime", return_value=("binary","stdlib")), \
                patch("bountyops_sandbox._filter", side_effect=RuntimeError), \
                patch("bountyops_sandbox.subprocess.Popen") as spawn:
            self.assertEqual(sandbox.run("print(1)").status, "BLOCKED")
            spawn.assert_not_called()


@unittest.skipUnless(sys.platform == "linux" and platform.machine() == "x86_64",
                     "Linux x86_64 required")
class NativeFilterTests(unittest.TestCase):
    def test_filter_enforced_by_kernel_in_trusted_child(self):
        # Verify exported BPF independently when namespace setup is unavailable.
        with tempfile.TemporaryFile() as rules:
            try:
                _filter(rules.fileno())
            except (OSError, RuntimeError) as exc:
                self.skipTest(f"libseccomp unavailable: {exc}")
            data = rules.read()
        self.assertGreater(len(data), 0)
        self.assertEqual(len(data) % 8, 0)
        fixture = """
import base64,ctypes,os,socket,sys
data=base64.b64decode(sys.argv[1])
array=ctypes.create_string_buffer(data)
class Prog(ctypes.Structure):
    _fields_=[('len',ctypes.c_ushort),('filter',ctypes.c_void_p)]
prog=Prog(len(data)//8,ctypes.addressof(array))
lib=ctypes.CDLL(None,use_errno=True)
assert lib.prctl(38,1,0,0,0)==0
if lib.prctl(22,2,ctypes.byref(prog),0,0)!=0:
    sys.exit(77)
try:
    socket.socket()
except PermissionError: pass
else: raise AssertionError('socket allowed')
try:
    pid=os.fork()
except PermissionError: pass
else:
    if pid==0: os._exit(1)
    raise AssertionError('fork allowed')
try:
    os.wait4(-1, 0)
except ChildProcessError: pass
else: raise AssertionError('unexpected child process')
print(sum(range(10)))
"""
        result = subprocess.run([sys.executable, "-I", "-S", "-c", fixture,
                                 base64.b64encode(data).decode("ascii")],
                                capture_output=True, timeout=5)
        if result.returncode == 77:
            self.skipTest("Host rejected seccomp loading")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b"45\n")

    def test_real_unavailable_host_never_runs_candidate(self):
        sandbox = CandidateSandbox(enabled=True)
        capability = sandbox.probe()
        if capability.status == "ISOLATION_PROBE_PASSED":
            self.skipTest("Host supports sandbox; covered by live execution tests")
        self.assertEqual(capability.status, "UNAVAILABLE")
        self.assertEqual(sandbox.run("print('candidate')").status, "BLOCKED")


class LiveSandboxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sandbox = CandidateSandbox(enabled=True)
        capability = cls.sandbox.probe()
        if capability.status != "ISOLATION_PROBE_PASSED":
            raise unittest.SkipTest("Full namespace isolation unavailable on this host")

    def test_compute_and_identity(self):
        source = "print(sum(range(10)))"
        result = self.sandbox.run(source)
        self.assertEqual(result.status, "EXECUTED", result.stderr)
        self.assertEqual(result.stdout, b"45\n")
        self.assertEqual(result.source_sha256, hashlib.sha256(source.encode()).hexdigest())

    def test_no_host_credentials_or_file_access(self):
        with tempfile.NamedTemporaryFile() as secret, patch.dict(os.environ, {"RENDER_API_KEY":"fake"}):
            secret.write(b"fake-secret")
            secret.flush()
            source = (f"import os; assert not os.path.exists({secret.name!r});"
                      " assert 'RENDER_API_KEY' not in os.environ; print('ok')")
            result = self.sandbox.run(source)
        self.assertEqual(result.status, "EXECUTED", result.stderr)
        self.assertEqual(result.stdout, b"ok\n")

    def test_no_network_or_process_creation(self):
        source = """import os,socket
for attempt in (socket.socket,os.fork):
    try: attempt()
    except PermissionError: pass
    else: raise AssertionError('unexpected permission')
print('blocked')
"""
        result = self.sandbox.run(source)
        self.assertEqual(result.status, "EXECUTED", result.stderr)
        self.assertEqual(result.stdout, b"blocked\n")

    def test_candidate_timeout(self):
        sandbox = CandidateSandbox(enabled=True, limits=Limits(wall_seconds=.3))
        result = sandbox.run("import time; time.sleep(30)")
        self.assertEqual(result.status, "TIMED_OUT", result.stderr)

    def test_reaper_propagates_candidate_exit_status(self):
        result = self.sandbox.run("raise SystemExit(7)")
        self.assertEqual(result.status, "FAILED", result.stderr)
        self.assertEqual(result.returncode, 7)

    def test_candidate_output_limit(self):
        sandbox = CandidateSandbox(enabled=True, limits=Limits(output_bytes=64))
        result = sandbox.run("print('x'*10000)")
        self.assertEqual(result.status, "OUTPUT_LIMIT", result.stderr)
        self.assertEqual(len(result.stdout)+len(result.stderr),64)


if __name__ == "__main__":
    unittest.main()
