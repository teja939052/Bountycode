"""Experimental Linux candidate sandbox, disabled unless its live probe passes.

Only one bounded Python source string, no checkout, credentials, dependency
installation, shell, external commands or provider access. The trusted host
must supply patched OS packages and keep system runtime directories free of
secrets. This is not VM isolation and has not been certified for hostile tenants.
Candidate exit status never constitutes trusted test evidence.
"""
from dataclasses import dataclass
import ctypes
import errno
import hashlib
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import time

from bountyops_execution import Limits, _capture, _kill_group, _LAUNCHER, _supported

BWRAP = "/usr/bin/bwrap"
PYTHON = "/usr/bin/python3"
LIBS = "/usr/lib/x86_64-linux-gnu"
LOADER = "/lib64/ld-linux-x86-64.so.2"
SCRATCH_BYTES = 8 * 1024 * 1024
# Default-deny native x86_64 filter; no networking, process creation, ptrace,
# mount, namespace, io_uring, BPF, keyring, or privilege-changing syscalls.
# execve is required for Bubblewrap to start the interpreter.
# Bubblewrap also applies this filter to its PID-namespace reaper.
# glibc wait() uses wait4 on x86_64; permit reaping existing children,
# not creating or signalling processes. The candidate's other restrictions
# and the PID-1 reaper must remain in place.
SYSCALLS = (
    "read", "write", "readv", "writev", "close", "openat", "newfstatat",
    "fstat", "stat", "lstat", "statx", "lseek", "pread64", "pwrite64",
    "getdents64", "readlink", "readlinkat", "access", "faccessat", "faccessat2",
    "mmap", "mprotect", "munmap", "mremap", "madvise", "brk",
    "arch_prctl", "set_tid_address", "set_robust_list", "rseq", "futex",
    "rt_sigaction", "rt_sigprocmask", "rt_sigreturn", "sigaltstack",
    "clock_gettime", "clock_nanosleep", "nanosleep", "gettimeofday",
    "getrandom", "getpid", "getppid", "gettid", "getuid", "geteuid",
    "getgid", "getegid", "getgroups", "getcwd", "chdir", "fchdir",
    "uname", "sysinfo", "getrlimit", "setrlimit", "prlimit64",
    "fcntl", "dup", "dup2", "dup3", "pipe", "pipe2",
    "poll", "ppoll", "select", "pselect6", "sched_yield", "sched_getaffinity",
    "mkdir", "mkdirat", "rmdir", "unlink", "unlinkat", "rename", "renameat",
    "renameat2", "ftruncate", "truncate", "fsync", "fdatasync", "umask",
    "getrusage", "times", "wait4", "execve", "exit", "exit_group",
)

# Bubblewrap sets PWD inside the sandbox even with --clearenv. Bind it
# to the sandbox directory, and require fixed values rather than only names.
_ENV_PROBE = """
expected_env = {'HOME': '/work', 'TMPDIR': '/work', 'PWD': '/work',
                'PATH': '/usr/bin', 'LANG': 'C', 'LC_ALL': 'C'}
assert set(os.environ) <= set(expected_env) | {'LC_CTYPE'}, 'unexpected environment key'
assert all(os.environ.get(k) == v for k, v in expected_env.items()), 'unexpected environment value'
assert os.environ.get('LC_CTYPE', 'C') in ('C', 'C.UTF-8', 'C.utf8'), 'unexpected locale'
"""

_PROBE = """
import os, socket, errno, resource
assert resource.getrlimit(resource.RLIMIT_CORE) == (0,0)
assert resource.getrlimit(resource.RLIMIT_NOFILE) == (32,32)
assert os.getcwd() == '/work'
for fd in range(3,32):
    try:
        os.fstat(fd)
    except OSError as e:
        assert e.errno == errno.EBADF
    else:
        raise AssertionError('unexpected inherited descriptor')
""" + _ENV_PROBE + """
for p in ('/home', '/root', '/etc', '/proc', '/sys', '/run', '/workspace'):
    assert not os.path.exists(p), p
assert sorted(os.listdir('/')) == ['lib','lib64','usr','work']
try:
    open('/escape','w')
except OSError as e:
    assert e.errno in (errno.EROFS, errno.EACCES)
else:
    raise AssertionError('root writable')
try:
    open('/usr/bin/probe','w')
except OSError as e:
    assert e.errno in (errno.EROFS, errno.EACCES)
else:
    raise AssertionError('runtime writable')
with open('/work/probe','w') as f:
    f.write('ok')
assert open('/work/probe').read() == 'ok'
assert os.statvfs('/work').f_blocks * os.statvfs('/work').f_frsize <= 8388608
try:
    socket.socket()
except PermissionError:
    pass
else:
    raise AssertionError('socket allowed')
try:
    pid = os.fork()
except PermissionError:
    pass
else:
    if pid == 0:
        os._exit(1)
    raise AssertionError('fork allowed')
try:
    os.wait4(-1, 0)
except ChildProcessError:
    pass
else:
    raise AssertionError('unexpected child process')
print('BOUNTYOPS_ISOLATION_PROBE_OK')
"""
# statvfs is needed by the trusted probe and harmless for mounted filesystems.
SYSCALLS += ("statfs", "fstatfs")


@dataclass(frozen=True)
class SandboxResult:
    status: str
    stdout: bytes = b""
    stderr: bytes = b""
    returncode: int | None = None
    source_sha256: str = ""
    failure_stage: str = ""
    failure_code: str = ""


def _safe_failure(stage, code, digest="", stderr=b""):
    # Diagnostics are intentionally categorical: never serialize exception text,
    # paths beyond the fixed runtime contract, environment values, or candidate output.
    return SandboxResult("UNAVAILABLE", stderr=stderr[:4096], source_sha256=digest,
                         failure_stage=stage, failure_code=code)


def isolation_diagnostics():
    """Return deterministic, non-secret host capability diagnostics."""
    checks = {
        "platform": "PASS" if _supported() and platform.machine() == "x86_64" else "FAIL",
        "bubblewrap": "PASS" if Path(BWRAP).is_file() else "MISSING",
        "python": "PASS" if Path(PYTHON).exists() else "MISSING",
        "runtime_libs": "PASS" if Path(LIBS).is_dir() and Path(LOADER).exists() else "MISSING",
        "libseccomp": "UNKNOWN",
    }
    try:
        ctypes.CDLL("libseccomp.so.2")
    except OSError:
        checks["libseccomp"] = "MISSING"
    else:
        checks["libseccomp"] = "PASS"
    return checks


def _runtime():
    if not _supported() or platform.machine() != "x86_64":
        raise RuntimeError("Unsupported sandbox platform")
    binary = Path(PYTHON).resolve(strict=True)
    if binary.parent != Path("/usr/bin") or not re.fullmatch(r"python3\.\d+", binary.name):
        raise RuntimeError("Unsupported system Python layout")
    stdlib = Path("/usr/lib") / binary.name
    for path in (Path(BWRAP), binary, stdlib, Path(LIBS), Path(LOADER)):
        if not path.exists():
            raise RuntimeError("Missing sandbox runtime")
    return str(binary), str(stdlib)


def _filter(fd):
    """Export a native libseccomp BPF program, failing on any missing rule."""
    lib = ctypes.CDLL("libseccomp.so.2")
    lib.seccomp_init.argtypes = [ctypes.c_uint32]
    lib.seccomp_init.restype = ctypes.c_void_p
    lib.seccomp_release.argtypes = [ctypes.c_void_p]
    lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
    lib.seccomp_syscall_resolve_name.restype = ctypes.c_int
    lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
    lib.seccomp_rule_add.restype = ctypes.c_int
    lib.seccomp_export_bpf.argtypes = [ctypes.c_void_p, ctypes.c_int]
    lib.seccomp_export_bpf.restype = ctypes.c_int
    context = lib.seccomp_init(0x00050000 | errno.EPERM)
    if not context:
        raise RuntimeError("Cannot initialize seccomp")
    try:
        for name in SYSCALLS:
            number = lib.seccomp_syscall_resolve_name(name.encode("ascii"))
            if number < 0 or lib.seccomp_rule_add(context, 0x7fff0000, number, 0) != 0:
                raise RuntimeError("Cannot install syscall policy")
        if lib.seccomp_export_bpf(context, fd) != 0:
            raise RuntimeError("Cannot export syscall policy")
        os.lseek(fd, 0, os.SEEK_SET)
    finally:
        lib.seccomp_release(context)


def _argv(runtime, filter_fd, source, limits):
    binary, stdlib = runtime
    return [
        BWRAP, "--unshare-user", "--unshare-pid", "--unshare-net",
        "--unshare-ipc", "--unshare-uts", "--disable-userns",
        "--die-with-parent", "--new-session", "--cap-drop", "ALL",
        "--clearenv", "--setenv", "HOME", "/work", "--setenv", "TMPDIR", "/work",
        "--setenv", "PWD", "/work",
        "--setenv", "LANG", "C", "--setenv", "LC_ALL", "C",
        "--setenv", "PATH", "/usr/bin",
        "--ro-bind", binary, "/usr/bin/python3",
        "--ro-bind", stdlib, stdlib,
        "--ro-bind", LIBS, LIBS,
        "--symlink", "usr/lib", "/lib",
        "--ro-bind", str(Path(LOADER).resolve()), LOADER,
        "--size", str(SCRATCH_BYTES), "--tmpfs", "/work",
        "--remount-ro", "/", "--chdir", "/work",
        "--seccomp", str(filter_fd), "--",
        "/usr/bin/python3", "-I", "-S", "-B", "-c", _LAUNCHER,
        str(limits.cpu_seconds), str(limits.memory_bytes),
        str(limits.file_bytes), str(limits.descriptors), source,
    ]


class CandidateSandbox:
    """Opt-in experimental execution; every run requires a fresh live probe."""
    def __init__(self, *, enabled=False, limits=Limits()):
        if type(enabled) is not bool or type(limits) is not Limits:
            raise ValueError("Invalid sandbox configuration")
        self._enabled = enabled
        self._limits = limits

    def _execute(self, source, limits):
        digest = hashlib.sha256(source.encode()).hexdigest()
        try:
            runtime = _runtime()
        except (OSError, RuntimeError, ValueError):
            checks = isolation_diagnostics()
            if checks["platform"] != "PASS": code = "UNSUPPORTED_PLATFORM"
            elif checks["bubblewrap"] != "PASS": code = "BWRAP_MISSING"
            elif checks["python"] != "PASS": code = "PYTHON_RUNTIME_MISSING"
            elif checks["runtime_libs"] != "PASS": code = "RUNTIME_LIBS_MISSING"
            else: code = "RUNTIME_LAYOUT_INVALID"
            return _safe_failure("runtime", code, digest)
        try:
            with tempfile.TemporaryFile() as rules:
                try:
                    _filter(rules.fileno())
                except (OSError, RuntimeError, ValueError):
                    code = "LIBSECCOMP_MISSING" if isolation_diagnostics()["libseccomp"] != "PASS" else "SECCOMP_POLICY_ERROR"
                    return _safe_failure("seccomp", code, digest)
                deadline = time.monotonic() + limits.wall_seconds
                try:
                    proc = subprocess.Popen(
                        _argv(runtime, rules.fileno(), source, limits),
                        env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"},
                        cwd="/", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE, close_fds=True, pass_fds=(rules.fileno(),),
                        start_new_session=True, shell=False,
                    )
                except (OSError, subprocess.SubprocessError):
                    return _safe_failure("spawn", "BWRAP_SPAWN_FAILED", digest)
                try:
                    status, out, err = _capture(proc, limits, deadline)
                finally:
                    try:
                        _kill_group(proc)
                    finally:
                        proc.stdout.close(); proc.stderr.close(); proc.wait(timeout=2)
                if proc.returncode != 0 and not status:
                    return SandboxResult("FAILED", out, err, proc.returncode, digest,
                                         "namespace", "BWRAP_OR_PROBE_REJECTED")
                return SandboxResult(status or "EXECUTED", out, err, proc.returncode, digest)
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError):
            return _safe_failure("execution", "EXECUTION_ERROR", digest)

    def probe(self):
        if not self._enabled:
            return SandboxResult("BLOCKED")
        # Fixed probe resources: candidate-specific limits cannot weaken the probe.
        result = self._execute(_PROBE, Limits())
        if (result.status == "EXECUTED" and result.returncode == 0
                and result.stdout == b"BOUNTYOPS_ISOLATION_PROBE_OK\n"
                and not result.stderr):
            return SandboxResult("ISOLATION_PROBE_PASSED")
        if result.status == "UNAVAILABLE":
            return result
        return _safe_failure("probe", result.failure_code or "PROBE_ASSERTION_FAILED",
                             result.source_sha256, result.stderr)

    def run(self, source):
        if (not self._enabled or type(source) is not str or not source
                or "\x00" in source):
            return SandboxResult("BLOCKED")
        try:
            if len(source.encode("utf-8")) > 32768:
                return SandboxResult("BLOCKED")
        except UnicodeError:
            return SandboxResult("BLOCKED")
        if self.probe().status != "ISOLATION_PROBE_PASSED":
            return SandboxResult("BLOCKED")
        return self._execute(source, self._limits)
