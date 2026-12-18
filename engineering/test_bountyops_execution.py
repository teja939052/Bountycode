import hashlib
import json
import os
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from bountyops_execution import Limits, TrustedRunner


@unittest.skipUnless(sys.platform == "linux", "Linux execution tests")
class ExecutionTests(unittest.TestCase):
    def run_check(self, source, **limits):
        return TrustedRunner({"probe": source}, Limits(**limits)).run(
            "probe", origin="controller")

    def test_success_and_source_identity(self):
        source = "print('hello')"
        result = self.run_check(source)
        self.assertTrue(result.passed)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"hello\n")
        self.assertEqual(result.source_sha256, hashlib.sha256(source.encode()).hexdigest())

    def test_failure_and_stderr(self):
        result = self.run_check("import sys; print('bad', file=sys.stderr); sys.exit(7)")
        self.assertEqual((result.status, result.returncode), ("FAIL", 7))
        self.assertEqual(result.stderr, b"bad\n")
        self.assertFalse(result.passed)

    def test_untrusted_origin_blocked_without_spawn(self):
        runner = TrustedRunner({"probe": "print('no')"})
        with patch("bountyops_execution.subprocess.Popen") as spawn:
            for origin in ("candidate", "implementer", "", None, ["controller"]):
                self.assertEqual(runner.run("probe", origin=origin).status, "BLOCKED")
            spawn.assert_not_called()

    def test_unknown_check_blocked_without_spawn(self):
        runner = TrustedRunner({"probe": "pass"})
        with patch("bountyops_execution.subprocess.Popen") as spawn:
            for name in ("unknown", "probe; echo x", [], None):
                self.assertEqual(runner.run(name, origin="controller").status, "BLOCKED")
            spawn.assert_not_called()

    def test_registry_copied(self):
        registry = {"probe": "print('original')"}
        runner = TrustedRunner(registry)
        registry["probe"] = "print('changed')"
        self.assertEqual(runner.run("probe", origin="controller").stdout, b"original\n")

    def test_unsupported_platform_blocks(self):
        with patch("bountyops_execution._supported", return_value=False), \
                patch("bountyops_execution.subprocess.Popen") as spawn:
            self.assertEqual(self.run_check("pass").status, "BLOCKED")
            spawn.assert_not_called()

    def test_environment_does_not_inherit_credentials(self):
        with patch.dict(os.environ, {
            "RENDER_API_KEY": "fake-render", "CLOUDFLARE_API_TOKEN": "fake-cloudflare",
            "GITHUB_TOKEN": "fake-github", "BOUNTYOPS_KEY": "fake-verifier",
            "PYTHONPATH": "/candidate", "LD_PRELOAD": "/not-real.so",
        }):
            result = self.run_check("import os, json; print(json.dumps(dict(os.environ)))")
        self.assertTrue(result.passed)
        env = json.loads(result.stdout)
        self.assertEqual(set(env), {"HOME", "TMPDIR", "LANG", "LC_ALL", "PATH"})
        self.assertNotEqual(env["HOME"], os.environ.get("HOME"))

    def test_workspace_private_and_removed(self):
        result = self.run_check(
            "import os, json; print(json.dumps([os.getcwd(), os.stat('.').st_mode & 511,"
            " os.environ['HOME']]))")
        self.assertTrue(result.passed)
        workspace, mode, home = json.loads(result.stdout)
        self.assertEqual(workspace, home)
        self.assertEqual(mode, 0o700)
        self.assertFalse(Path(workspace).exists())

    def test_stdin_closed(self):
        self.assertEqual(self.run_check("print(repr(input()))").status, "FAIL")
        self.assertEqual(self.run_check("import sys; print(sys.stdin.read() == '')").stdout,
                         b"True\n")

    def test_inheritable_descriptor_not_passed(self):
        read, write = os.pipe()
        try:
            os.set_inheritable(write, True)
            result = self.run_check(
                f"import os; print(os.path.exists('/proc/self/fd/{write}'))")
            self.assertEqual(result.stdout, b"False\n")
        finally:
            os.close(read)
            os.close(write)

    def test_timeout(self):
        start = time.monotonic()
        result = self.run_check("import time; time.sleep(20)", wall_seconds=0.2)
        self.assertEqual(result.status, "TIMED_OUT")
        self.assertLess(time.monotonic() - start, 3)

    def test_closed_streams_do_not_bypass_deadline(self):
        result = self.run_check("import os,time; os.close(1); os.close(2); time.sleep(20)",
                                wall_seconds=0.2)
        self.assertEqual(result.status, "TIMED_OUT")

    def test_output_exact_limit_passes(self):
        result = self.run_check("import os; os.write(1,b'x'*100)", output_bytes=100)
        self.assertTrue(result.passed)
        self.assertEqual(len(result.stdout), 100)

    def test_output_over_limit(self):
        result = self.run_check("import os; os.write(1,b'x'*100000)", output_bytes=100)
        self.assertEqual(result.status, "OUTPUT_LIMIT")
        self.assertEqual(len(result.stdout), 100)

    def test_combined_output_limit(self):
        result = self.run_check("import os; os.write(1,b'x'*80); os.write(2,b'y'*80)",
                                output_bytes=100)
        self.assertEqual(result.status, "OUTPUT_LIMIT")
        self.assertEqual(len(result.stdout) + len(result.stderr), 100)

    def test_resource_limits_applied(self):
        result = self.run_check(
            "import resource as r,json; print(json.dumps([r.getrlimit(x) for x in "
            "[r.RLIMIT_CPU,r.RLIMIT_AS,r.RLIMIT_FSIZE,r.RLIMIT_NOFILE,r.RLIMIT_CORE]]))",
            cpu_seconds=1, memory_bytes=64*1024*1024, file_bytes=1024, descriptors=24)
        self.assertTrue(result.passed)
        self.assertEqual(json.loads(result.stdout),
                         [[1,1], [67108864,67108864], [1024,1024], [24,24], [0,0]])

    def test_memory_limit(self):
        result = self.run_check("x=bytearray(256*1024*1024)", memory_bytes=64*1024*1024)
        self.assertEqual(result.status, "FAIL")
        self.assertIn(b"MemoryError", result.stderr)

    def test_file_size_limit(self):
        result = self.run_check("with open('large','wb') as f: f.write(b'x'*8192)",
                                file_bytes=1024)
        self.assertEqual(result.status, "FAIL")

    def test_cpu_limit(self):
        result = self.run_check("while True: pass", cpu_seconds=1, wall_seconds=5)
        self.assertEqual(result.status, "FAIL")
        self.assertLess(result.returncode, 0)

    def assert_stopped(self, pid):
        # A killed orphan can remain as a zombie until its parent reaps it.
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            try:
                state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
                if state == "Z":
                    return
            except (FileNotFoundError, ProcessLookupError):
                return
            time.sleep(0.01)
        self.fail("Descendant still active")

    def test_descendant_with_inherited_pipes_killed_on_timeout(self):
        source = ("import os,time; pid=os.fork();\n"
                  "if pid == 0: time.sleep(30)\n"
                  "else: print(pid,flush=True)")
        result = self.run_check(source, wall_seconds=0.3)
        self.assertEqual(result.status, "TIMED_OUT")
        self.assert_stopped(int(result.stdout))

    def test_descendant_cleaned_after_normal_exit(self):
        source = ("import os,time; pid=os.fork();\n"
                  "if pid == 0:\n os.close(1); os.close(2); time.sleep(30)\n"
                  "else: print(pid,flush=True)")
        result = self.run_check(source)
        self.assertTrue(result.passed)
        self.assert_stopped(int(result.stdout))

    def test_resource_setup_failure_not_pass(self):
        with patch("bountyops_execution._LAUNCHER", "import sys; sys.exit(125)"):
            result = self.run_check("print('must not execute')")
        self.assertEqual(result.status, "ERROR")
        self.assertEqual(result.stdout, b"")

    def test_syntax_error_not_pass(self):
        self.assertEqual(self.run_check("if :").status, "FAIL")

    def test_launch_error_fails_closed(self):
        with patch("bountyops_execution.subprocess.Popen", side_effect=OSError):
            self.assertEqual(self.run_check("pass").status, "ERROR")

    def test_invalid_limits(self):
        for kwargs in ({"wall_seconds": float("nan")}, {"wall_seconds": 0},
                       {"cpu_seconds": True}, {"memory_bytes": 0},
                       {"file_bytes": -1}, {"descriptors": 1}, {"output_bytes": 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Limits(**kwargs)

    def test_invalid_registry(self):
        for registry in ({"../x": "pass"}, {"x": ""}, {"x": "a\x00b"},
                         {"x": "a"*32769}, {"x": 123}, []):
            with self.subTest(registry=type(registry)), self.assertRaises(ValueError):
                TrustedRunner(registry)


if __name__ == "__main__":
    unittest.main()
