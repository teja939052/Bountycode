"""Bounded Linux execution for trusted, controller-owned Python checks only.

No candidate source, repository scripts, shell commands or arbitrary environment
variables may enter this runner. Registry construction is a trusted-control-plane
operation. This is NOT a filesystem/network/UID isolation boundary. An untrusted
execution request is always blocked, even when it names a registered check.
"""
from dataclasses import dataclass
import hashlib
import math
import os
import selectors
import signal
import subprocess
import sys
import tempfile
import time
from types import MappingProxyType
import re

# Apply limits inside a fresh interpreter rather than using preexec_fn.
_LAUNCHER = """
import resource, sys
try:
    cpu, memory, file_size, descriptors = map(int, sys.argv[1:5])
    for kind, amount in (
        (resource.RLIMIT_CPU, cpu),
        (resource.RLIMIT_AS, memory),
        (resource.RLIMIT_FSIZE, file_size),
        (resource.RLIMIT_NOFILE, descriptors),
        (resource.RLIMIT_CORE, 0),
    ):
        resource.setrlimit(kind, (amount, amount))
except Exception:
    sys.exit(125)
source = sys.argv[5]
sys.argv = ['trusted-check']
exec(compile(source, '<trusted-check>', 'exec'), {'__name__': '__main__'})
"""


@dataclass(frozen=True)
class Limits:
    wall_seconds: float = 5.0
    cpu_seconds: int = 2
    memory_bytes: int = 128 * 1024 * 1024
    file_bytes: int = 1024 * 1024
    descriptors: int = 32
    output_bytes: int = 64 * 1024

    def __post_init__(self):
        if (type(self.wall_seconds) not in (int, float)
                or not math.isfinite(self.wall_seconds)
                or not 0 < self.wall_seconds <= 60):
            raise ValueError("Invalid wall-clock limit")
        for value, lower, upper in (
            (self.cpu_seconds, 1, 30),
            (self.memory_bytes, 32 * 1024 * 1024, 1024 * 1024 * 1024),
            (self.file_bytes, 1, 32 * 1024 * 1024),
            (self.descriptors, 16, 128),
            (self.output_bytes, 1, 1024 * 1024),
        ):
            if type(value) is not int or not lower <= value <= upper:
                raise ValueError("Invalid resource limit")


@dataclass(frozen=True)
class Result:
    status: str
    check_id: str
    source_sha256: str = ""
    returncode: int | None = None
    stdout: bytes = b""
    stderr: bytes = b""

    @property
    def passed(self):
        return self.status == "PASS"


def _supported():
    return sys.platform == "linux" and all(
        hasattr(os, name) for name in ("waitid", "WNOWAIT", "P_PID", "killpg")
    )


def _exited_without_reaping(pid):
    # Preserve the leader PID until group cleanup. Do not poll()/wait() here.
    return os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None


def _kill_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _capture(proc, limits, deadline):
    streams = {"stdout": bytearray(), "stderr": bytearray()}
    total = 0
    status = None
    with selectors.DefaultSelector() as selector:
        for name in streams:
            pipe = getattr(proc, name)
            os.set_blocking(pipe.fileno(), False)
            selector.register(pipe, selectors.EVENT_READ, name)
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                status = "TIMED_OUT"
                break
            if not selector.get_map():
                if _exited_without_reaping(proc.pid):
                    break
                time.sleep(min(remaining, 0.01))
                continue
            for key, _ in selector.select(min(remaining, 0.05)):
                try:
                    chunk = os.read(key.fd, min(65536, limits.output_bytes - total + 1))
                except BlockingIOError:
                    continue
                if not chunk:
                    selector.unregister(key.fileobj)
                    continue
                room = limits.output_bytes - total
                streams[key.data].extend(chunk[:room])
                total += min(room, len(chunk))
                if len(chunk) > room:
                    status = "OUTPUT_LIMIT"
                    break
            if status:
                break
    return status, bytes(streams["stdout"]), bytes(streams["stderr"])


class TrustedRunner:
    """A registry is supplied by trusted code, not loaded from candidate inputs."""
    def __init__(self, registry, limits=Limits()):
        if type(registry) is not dict or type(limits) is not Limits:
            raise ValueError("Invalid trusted configuration")
        checks = {}
        for name, source in registry.items():
            if (type(name) is not str or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", name)
                    or type(source) is not str or not source
                    or "\x00" in source or len(source.encode("utf-8")) > 32768):
                raise ValueError("Invalid trusted check registration")
            checks[name] = source
        self._checks = MappingProxyType(checks)
        self._limits = limits

    def run(self, check_id, *, origin):
        # The origin must be decided by the trusted control plane, never supplied
        # as a self-asserted privilege by a candidate or a remote request.
        if (type(origin) is not str or origin != "controller"
                or type(check_id) is not str or check_id not in self._checks):
            return Result("BLOCKED", "")
        if not _supported():
            return Result("BLOCKED", check_id)
        source = self._checks[check_id]
        digest = hashlib.sha256(source.encode("utf-8")).hexdigest()
        limits = self._limits
        try:
            with tempfile.TemporaryDirectory(prefix="bountyops-check-") as workspace:
                env = {"HOME": workspace, "TMPDIR": workspace, "LANG": "C",
                       "LC_ALL": "C", "PATH": "/usr/bin:/bin"}
                argv = [sys.executable, "-I", "-S", "-c", _LAUNCHER,
                        str(limits.cpu_seconds), str(limits.memory_bytes),
                        str(limits.file_bytes), str(limits.descriptors), source]
                deadline = time.monotonic() + limits.wall_seconds
                proc = subprocess.Popen(
                    argv, cwd=workspace, env=env, stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    close_fds=True, start_new_session=True, shell=False,
                )
                try:
                    status, out, err = _capture(proc, limits, deadline)
                finally:
                    try:
                        # Also clean up descendants on a normal leader exit.
                        _kill_group(proc)
                    finally:
                        proc.stdout.close()
                        proc.stderr.close()
                        proc.wait(timeout=2)
                if status is None:
                    status = ("PASS" if proc.returncode == 0 else
                              "ERROR" if proc.returncode == 125 else "FAIL")
                return Result(status, check_id, digest, proc.returncode, out, err)
        except (OSError, ValueError, subprocess.SubprocessError):
            return Result("ERROR", check_id, digest)
