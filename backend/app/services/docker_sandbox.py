import asyncio
import docker
import tempfile
import os
import json
import time
import uuid
from typing import Dict, Any, Optional, List
from datetime import datetime, timezone
from dataclasses import dataclass
from app.config import get_settings
from app.services.request_metrics import metrics as request_metrics
from app.services.structured_logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


@dataclass
class SandboxResult:
    success: bool
    exit_code: int = 1
    stdout: str = ""
    stderr: str = ""
    compile_error: Optional[str] = None
    execution_time: float = 0.0
    memory_usage: int = 0
    error: Optional[str] = None
    language: str = ""
    source: str = "docker_sandbox"
    outcome: Optional[str] = None


LANGUAGE_CONFIGS = {
    "python": {
        "image": "python:3.11-slim",
        "file_ext": "py",
        "compile_cmd": None,
        "run_cmd": "python {filename}",
    },
    "javascript": {
        "image": "node:20-slim",
        "file_ext": "js",
        "compile_cmd": None,
        "run_cmd": "node {filename}",
    },
    "typescript": {
        "image": "node:20-slim",
        "file_ext": "ts",
        "compile_cmd": "npx tsc {filename} --noEmit --skipLibCheck",
        "run_cmd": "node {filename}".replace(".ts", ".js"),
    },
    "java": {
        "image": "eclipse-temurin:17-jdk",
        "file_ext": "java",
        "compile_cmd": "javac -J-Xmx96m -J-XX:+UseSerialGC -J-XX:ActiveProcessorCount=2 {filename}",
        "run_cmd": "java -Xmx96m -XX:+UseSerialGC -XX:ActiveProcessorCount=2 {classname}",
    },
    "cpp": {
        "image": "gcc:13",
        "file_ext": "cpp",
        "compile_cmd": "g++ -std=c++17 -O2 -pipe -static -s {filename} -o {output}",
        "run_cmd": "./{output}",
    },
    "c": {
        "image": "gcc:13",
        "file_ext": "c",
        "compile_cmd": "gcc -std=c11 -O2 -pipe -static -s {filename} -o {output}",
        "run_cmd": "./{output}",
    },
    "go": {
        "image": "golang:1.21",
        "file_ext": "go",
        "compile_cmd": None,
        "run_cmd": "go run {filename}",
    },
    "rust": {
        "image": "rust:1.75",
        "file_ext": "rs",
        "compile_cmd": "rustc {filename} -o {output}",
        "run_cmd": "./{output}",
    },
    "ruby": {
        "image": "ruby:3.2-slim",
        "file_ext": "rb",
        "compile_cmd": None,
        "run_cmd": "ruby {filename}",
    },
    "php": {
        "image": "php:8.2-cli",
        "file_ext": "php",
        "compile_cmd": None,
        "run_cmd": "php {filename}",
    },
    "swift": {
        "image": "swift:5.9",
        "file_ext": "swift",
        "compile_cmd": "swiftc {filename} -o {output}",
        "run_cmd": "./{output}",
    },
    "kotlin": {
        "image": "openjdk:17-slim",
        "file_ext": "kt",
        "compile_cmd": "kotlinc {filename} -include-runtime -d {output}.jar",
        "run_cmd": "java -jar {output}.jar",
    },
}


MAX_CAPTURE_BYTES = 256 * 1024


def _bounded_logs(container, *, stdout):
    """Read at most the configured output budget, never materialize huge logs."""
    stream = container.logs(stdout=stdout, stderr=not stdout, stream=True)
    data = bytearray()
    lines = 0
    try:
        for chunk in stream:
            lines += chunk.count(b"\n")
            if len(data) + len(chunk) > MAX_CAPTURE_BYTES or lines > 4096:
                return "", True
            data.extend(chunk)
        return data.decode("utf-8", errors="replace"), False
    finally:
        close = getattr(stream, "close", None)
        if close:
            close()


class DockerSandbox:
    """Secure Docker-based code execution sandbox."""

    def __init__(self):
        self._client: Optional[docker.DockerClient] = None
        self._client_lock = asyncio.Lock()
        self._image_cache: Dict[str, bool] = {}

    async def _get_client(self) -> docker.DockerClient:
        if self._client is not None:
            try:
                self._client.ping()
                return self._client
            except Exception:
                self._client = None

        async with self._client_lock:
            if self._client is None:
                self._client = docker.from_env()
        return self._client

    async def _ensure_image(self, image_name: str) -> bool:
        """Pull image if not present locally."""
        if image_name in self._image_cache:
            return True

        try:
            client = await self._get_client()
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, lambda: client.images.pull(image_name))
            self._image_cache[image_name] = True
            logger.info("Docker image pulled: %s", image_name)
            return True
        except Exception as e:
            logger.error("Failed to prepare Docker image %s (%s)", image_name, type(e).__name__)
            return False

    async def execute(
        self,
        code: str,
        language: str,
        stdin: str = "",
        timeout: int = 5,
    ) -> SandboxResult:
        """Execute code in Docker sandbox."""
        lang = language.lower()
        if lang not in LANGUAGE_CONFIGS:
            return SandboxResult(
                success=False,
                error=f"Language '{language}' not supported",
                language=language,
            )

        config = LANGUAGE_CONFIGS[lang]
        if not await self._ensure_image(config["image"]):
            return SandboxResult(
                success=False,
                error=f"Failed to prepare execution environment for {language}",
                outcome="infrastructure_failure",
                language=language,
            )

        # Generate unique filenames
        job_id = str(uuid.uuid4())[:8]
        filename = "Main.java" if lang == "java" else f"main.{config['file_ext']}"
        output_name = f"main_{job_id}"

        # Prepare code file
        with tempfile.TemporaryDirectory() as tmpdir:
            code_path = os.path.join(tmpdir, filename)
            with open(code_path, "w", encoding="utf-8") as f:
                f.write(code)
            # A private 0700 bind mount must be writable by the non-root
            # container compiler, including CI hosts whose UID is not 1000.
            # Do not loosen its permissions to world-writable.
            if os.name == "posix" and os.getuid() == 0:
                os.chown(tmpdir, 1000, 1000)
                os.chown(code_path, 1000, 1000)

            # Compile the exact submitted Java source; never replace a learner's
            # program with a successful empty Main class.

            started = time.perf_counter()

            try:
                client = await self._get_client()
                # Compile if needed
                compile_error = None
                if config["compile_cmd"]:
                    compile_cmd = config["compile_cmd"].format(
                        filename=filename,
                        output=output_name,
                        classname="Main",
                    )
                    compile_result = await self._run_in_container(
                        client=client,
                        image=config["image"],
                        command=f"sh -c '{compile_cmd}'",
                        working_dir="/workspace",
                        volumes={tmpdir: {"bind": "/workspace", "mode": "rw"}},
                        timeout=timeout,
                    )
                    if compile_result.get("outcome") in {"infrastructure_failure", "resource_limit", "termination_unknown", "output_limit"}:
                        return SandboxResult(success=False, error="Compilation could not complete.",
                            outcome=compile_result["outcome"], language=language)
                    if compile_result["exit_code"] != 0:
                        compile_error = compile_result["stderr"] or "Compilation failed."
                        return SandboxResult(
                            success=False,
                            exit_code=compile_result["exit_code"],
                            stdout=compile_result["stdout"],
                            stderr=compile_result["stderr"],
                            compile_error=compile_error,
                            outcome="compilation_failure",
                            execution_time=(time.perf_counter() - started) * 1000,
                            language=language,
                        )

                # Run the code
                run_cmd = config["run_cmd"].format(
                    filename=filename,
                    output=output_name,
                    classname="Main",
                )
                run_result = await self._run_in_container(
                    client=client,
                    image=config["image"],
                    command=f"sh -c '{run_cmd}'",
                    working_dir="/workspace",
                    volumes={tmpdir: {"bind": "/workspace", "mode": "rw"}},
                    stdin=stdin,
                    timeout=timeout,
                )

                execution_time = (time.perf_counter() - started) * 1000
                if run_result.get("outcome") in {"infrastructure_failure", "resource_limit", "termination_unknown", "output_limit"}:
                    return SandboxResult(success=False, error="Execution could not complete.",
                        outcome=run_result["outcome"], language=language, execution_time=execution_time)
                success = run_result["exit_code"] == 0

                return SandboxResult(
                    success=success,
                    exit_code=run_result["exit_code"],
                    stdout=run_result["stdout"].strip(),
                    stderr=run_result["stderr"].strip(),
                    compile_error=compile_error,
                    outcome="success" if success else "runtime_failure",
                    execution_time=execution_time,
                    memory_usage=run_result.get("memory_usage", 0),
                    language=language,
                )

            except asyncio.TimeoutError:
                return SandboxResult(
                    success=False,
                    error="Execution timed out",
                    outcome="timeout",
                    execution_time=(time.perf_counter() - started) * 1000,
                    language=language,
                )
            except Exception as e:
                logger.error("Sandbox execution failed (%s)", type(e).__name__)
                return SandboxResult(
                    success=False,
                    error="Sandbox unavailable; please retry.",
                    outcome="infrastructure_failure",
                    execution_time=(time.perf_counter() - started) * 1000,
                    language=language,
                )

    async def _run_in_container(
        self,
        client: docker.DockerClient,
        image: str,
        command: str,
        working_dir: str,
        volumes: Dict[str, Dict[str, str]],
        stdin: str = "",
        timeout: int = 5,
    ) -> Dict[str, Any]:
        """Run a command in a container with strict resource limits."""
        loop = asyncio.get_event_loop()

        container_config = {
            "image": image,
            "command": ["sh", "-c", command],
            "working_dir": working_dir,
            "volumes": volumes,
            "stdin_open": bool(stdin),
            "detach": True,
            # Keep log storage bounded. Rotation threshold exceeds the captured
            # output budget so a rotated stream cannot be accepted as complete.
            "log_config": docker.types.LogConfig(type="json-file",
                config={"max-size":"16m","max-file":"2"}),

            "cpu_quota": settings.DOCKER_SANDBOX_CPU_QUOTA,
            "cpu_period": 100000,
            "mem_limit": settings.DOCKER_SANDBOX_MEMORY_LIMIT,
            "memswap_limit": settings.DOCKER_SANDBOX_MEMORY_LIMIT,
            "pids_limit": settings.DOCKER_SANDBOX_PIDS_LIMIT,
            "network_disabled": settings.DOCKER_SANDBOX_NETWORK_DISABLED,
            "read_only": settings.DOCKER_SANDBOX_READ_ONLY_ROOTFS,
            "tmpfs": {"/tmp": "noexec,nosuid,size=50m"} if settings.DOCKER_SANDBOX_TMPFS else None,
            "security_opt": ["no-new-privileges"],
            "cap_drop": ["ALL"],
            "user": (f"{os.getuid()}:{os.getgid()}" if os.name == "posix" and os.getuid() != 0
                     else "1000:1000"),  # Non-root, matches the private bind mount
        }

        # Filter None values
        container_config = {k: v for k, v in container_config.items() if v is not None}

        # The blocking SDK call can create a live container after the awaiting
        # request has been cancelled. Shield creation so we retain its handle
        # and remove it before the caller's temporary workspace is destroyed.
        creation = loop.run_in_executor(None, lambda: client.containers.run(**container_config))
        try:
            container = await asyncio.shield(creation)
        except asyncio.CancelledError:
            async def finish_cleanup(future):
                # A second client cancellation must not orphan the SDK call.
                while not future.done():
                    try:
                        await asyncio.shield(future)
                    except asyncio.CancelledError:
                        continue
                return future.result()

            try:
                abandoned = await finish_cleanup(creation)
                await finish_cleanup(loop.run_in_executor(None, lambda: abandoned.remove(force=True)))
            except Exception as exc:
                logger.warning("Cancelled sandbox launch cleanup failed (%s)", type(exc).__name__)
            raise

        try:
            # Wait for container to finish with timeout
            def wait_with_stdin():
                if stdin:
                    # Write stdin to container
                    sock = container.attach_socket(params={"stdin": 1, "stream": 1})
                    try:
                        sock._sock.sendall(stdin.encode("utf-8"))
                        sock._sock.shutdown(1)  # SHUT_WR
                    finally:
                        sock.close()

                result = container.wait(timeout=timeout + 5)
                stdout, out_limited = _bounded_logs(container, stdout=True)
                stderr, err_limited = _bounded_logs(container, stdout=False)
                return result, stdout, stderr, out_limited or err_limited

            result, stdout, stderr, limited = await asyncio.wait_for(
                loop.run_in_executor(None, wait_with_stdin),
                timeout=timeout + 2,  # Extra buffer for container startup
            )

            exit_code = result.get("StatusCode")
            # Docker status, not output text, distinguishes sandbox failure.
            # Shell-reserved and signal-shaped exit values are ambiguous.
            container.reload()
            state = container.attrs.get("State", {})
            wait_error = result.get("Error")
            if isinstance(wait_error, dict):
                wait_error = wait_error.get("Message")
            if state.get("OOMKilled") is True:
                outcome = "resource_limit"
            elif wait_error or state.get("Error") or type(exit_code) is not int:
                outcome = "infrastructure_failure"
            elif limited:
                outcome = "output_limit"
            elif exit_code in {125, 126, 127} or exit_code >= 128 or exit_code < 0:
                outcome = "termination_unknown"
            else:
                outcome = None
            memory_usage = 0
            try:
                stats = container.stats(stream=False)
                memory_usage = stats.get("memory_stats", {}).get("max_usage", 0)
            except Exception:
                pass

            return {
                "exit_code": exit_code,
                "outcome": outcome,
                "stdout": stdout,
                "stderr": stderr,
                "memory_usage": memory_usage,
            }

        except asyncio.TimeoutError:
            try:
                await loop.run_in_executor(None, container.kill)
            except Exception as exc:
                logger.warning("Sandbox termination failed (%s)", type(exc).__name__)
            raise
        finally:
            try:
                await loop.run_in_executor(None, lambda: container.remove(force=True))
            except Exception as exc:
                logger.warning("Sandbox cleanup failed (%s)", type(exc).__name__)

    def _split_logs(self, logs: str) -> tuple[str, str]:
        """Split mixed stdout/stderr logs (Docker doesn't separate by default in some configs)."""
        # For simplicity, return all as stdout; stderr will be captured via exit code
        return logs, ""

    async def close(self):
        """Close Docker client."""
        if self._client:
            self._client.close()
            self._client = None


# Global sandbox instance
_docker_sandbox: Optional[DockerSandbox] = None


def get_docker_sandbox() -> DockerSandbox:
    global _docker_sandbox
    if _docker_sandbox is None:
        _docker_sandbox = DockerSandbox()
    return _docker_sandbox

async def LANGUAGE_CONFIGS_stub(user_id: str) -> dict:
    """Stub for LANGUAGE_CONFIGS."""
    return {"user_id": user_id}


async def SandboxResult_stub(user_id: str) -> dict:
    """Stub for SandboxResult."""
    return {"user_id": user_id}
