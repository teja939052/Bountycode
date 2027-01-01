"""Existing sandbox boundary, with an explicit opt-in real Docker CI gate.

Only fixed test-author programs are executed. No arbitrary submissions or
production configuration/services are used.
"""
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from app.services.compiler_result import case_projection, execution_category
from app.services.code_execution_worker import CodeExecutionWorker
from app.services.docker_sandbox import DockerSandbox
from tests.test_j02_function_grading import FIXTURES as FUNCTION_FIXTURES, CONTRACT, CASES


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["infrastructure_failure", "resource_limit", "termination_unknown"])
async def test_ambiguous_compile_stage_cannot_grade(outcome):
    sandbox = DockerSandbox()
    sandbox._ensure_image = AsyncMock(return_value=True)
    sandbox._get_client = AsyncMock(return_value=object())
    sandbox._run_in_container = AsyncMock(return_value={
        "exit_code": 137, "outcome": outcome, "stdout": "", "stderr": "fixture",
    })
    result = await sandbox.execute("class Main {}", "java")
    projected = CodeExecutionWorker._sandbox_result_to_dict(None, result)
    assert execution_category(projected) == outcome
    assert case_projection(0, {"expected": ""}, projected, str.strip) is None
    assert sandbox._run_in_container.await_count == 1


@pytest.mark.asyncio
async def test_java_source_not_replaced_and_empty_compile_stderr_still_fails():
    sandbox = DockerSandbox()
    sandbox._ensure_image = AsyncMock(return_value=True)
    sandbox._get_client = AsyncMock(return_value=object())
    source = "class Main { invalid }"

    async def compile_stage(**kwargs):
        from pathlib import Path
        folder = next(iter(kwargs["volumes"]))
        assert (Path(folder) / "Main.java").read_text() == source
        assert "Main.java" in kwargs["command"]
        return {"exit_code": 1, "stdout": "", "stderr": ""}

    sandbox._run_in_container = AsyncMock(side_effect=compile_stage)
    result = await sandbox.execute(source, "java")
    assert result.outcome == "compilation_failure"
    assert result.compile_error == "Compilation failed."


@pytest.mark.asyncio
@pytest.mark.parametrize("wait,state,expected", [
    ({"StatusCode": 137}, {"OOMKilled": True}, "resource_limit"),
    ({"StatusCode": 127}, {}, "termination_unknown"),
    ({"StatusCode": 1, "Error": {"Message": "fixture"}}, {}, "infrastructure_failure"),
    ({}, {}, "infrastructure_failure"),
    ({"StatusCode": 0}, {}, None),
])
async def test_docker_structured_exit_classification(wait, state, expected):
    sandbox = DockerSandbox()
    container = Mock()
    container.wait.return_value = wait
    container.logs.return_value = []
    container.attrs = {"State": state}
    container.stats.return_value = {}
    client = SimpleNamespace(containers=SimpleNamespace(run=Mock(return_value=container)))
    result = await sandbox._run_in_container(client, "fixture", "true", "/workspace", {})
    assert result["outcome"] == expected
    config = client.containers.run.call_args.kwargs
    assert config["network_disabled"] and config["read_only"]
    assert config["cap_drop"] == ["ALL"] and config["user"].split(":")[0] != "0"
    container.remove.assert_called_once_with(force=True)


FIXTURES = {
    "c": ('#include <stdio.h>\nint main(void){ int x; if (scanf("%d", &x)!=1) return 1; printf("%d", x*2); return 0; }', "int main( {"),
    "cpp": ('#include <iostream>\nint main(){ int x; if (!(std::cin >> x)) return 1; std::cout << x*2; }', "int main( {"),
    "python": ('print(int(input()) * 2)', 'raise ValueError("fixture")'),
    "java": ('import java.util.Scanner; public class Main { public static void main(String[] args) { System.out.println(new Scanner(System.in).nextInt() * 2); } }',
             "public class Main { invalid }"),
}


@pytest.mark.skipif(os.environ.get("BOUNTYCODE_RUN_DOCKER_FIXTURES") != "1",
                    reason="requires actual Docker daemon, explicitly enabled in isolated CI")
@pytest.mark.asyncio
@pytest.mark.parametrize("language", list(FIXTURES))
async def test_actual_docker_isolated_reference_and_failure(language):
    sandbox = DockerSandbox()
    code, invalid = FIXTURES[language]
    try:
        ok = await sandbox.execute(code, language, stdin="21\n", timeout=20)
        assert ok.success and ok.exit_code == 0 and ok.stdout == "42", ok
        assert ok.outcome == "success"
        fail = await sandbox.execute(invalid, language, timeout=20)
        assert fail.outcome == ("runtime_failure" if language == "python" else "compilation_failure"), fail
        assert not fail.success
    finally:
        await sandbox.close()


@pytest.mark.asyncio
async def test_docker_client_unavailable_is_a_provider_failure():
    sandbox = DockerSandbox()
    sandbox._get_client = AsyncMock(side_effect=RuntimeError("private transport detail"))
    value = await sandbox.execute("print(42)", "python")
    assert value.outcome == "infrastructure_failure" and not value.success
    assert "private transport detail" not in value.error


@pytest.mark.skipif(os.name != "posix", reason="Unix Domain Socket transport")
def test_installed_docker_sdk_can_negotiate_unix_transport():
    """A local protocol fixture (not an actual daemon) detects SDK/requests drift."""
    import docker
    import http.server
    import socketserver
    import tempfile
    from threading import Thread
    from pathlib import Path

    class VersionHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/version":
                value = b'{"ApiVersion":"1.44"}'
            elif self.path.endswith("/_ping"):
                value = b"OK"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Length", str(len(value)))
            self.end_headers()
            self.wfile.write(value)

        def log_message(self, *args):
            pass

    # AF_UNIX paths have a platform length limit; avoid long CI pytest paths.
    with tempfile.TemporaryDirectory(prefix="bc-docker-proto-") as folder:
        path = str(Path(folder) / "api.sock")
        try:
            server = socketserver.UnixStreamServer(path, VersionHandler)
        except PermissionError:
            if os.environ.get("BOUNTYCODE_RUN_DOCKER_FIXTURES") == "1":
                raise
            pytest.skip("local runner forbids Unix sockets")
        with server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                client = docker.DockerClient(base_url="unix://" + path, version="auto", timeout=2)
                try:
                    assert client.ping()
                finally:
                    client.close()
            finally:
                server.shutdown()
                thread.join(timeout=3)


def test_docker_requests_adapter_resolves_unix_pool_without_connecting():
    import requests
    from docker.transport.unixconn import UnixHTTPAdapter, UnixHTTPConnectionPool

    adapter = UnixHTTPAdapter("http+unix:///tmp/bountycode-fixture.sock")
    try:
        request = requests.Request("GET", "http+docker://localhost/version").prepare()
        pool = adapter.get_connection_with_tls_context(request, True)
        assert isinstance(pool, UnixHTTPConnectionPool)
    finally:
        adapter.close()


@pytest.mark.asyncio
async def test_log_budget_returns_ungradable_output_limit_and_cleans_up():
    from app.services.docker_sandbox import MAX_CAPTURE_BYTES
    sandbox = DockerSandbox()
    container = Mock()
    container.wait.return_value = {"StatusCode": 0}
    container.logs.side_effect = [iter([b"x" * MAX_CAPTURE_BYTES, b"x"]), iter([b""])]
    container.attrs = {"State": {}}
    container.stats.return_value = {}
    client = SimpleNamespace(containers=SimpleNamespace(run=Mock(return_value=container)))
    result = await sandbox._run_in_container(client, "fixture", "true", "/workspace", {})
    assert result["outcome"] == "output_limit" and result["stdout"] == ""
    assert client.containers.run.call_args.kwargs["log_config"]["Config"]["max-size"] == "16m"
    container.remove.assert_called_once_with(force=True)


@pytest.mark.skipif(os.environ.get("BOUNTYCODE_RUN_DOCKER_FIXTURES") != "1",
                    reason="requires actual Docker daemon, explicitly enabled in isolated CI")
@pytest.mark.asyncio
async def test_actual_docker_output_budget_and_timeout():
    sandbox = DockerSandbox()
    try:
        flood = await sandbox.execute("print('x' * 300000)", "python", timeout=10)
        assert not flood.success and flood.outcome == "output_limit", flood
        timeout = await sandbox.execute("while True: pass", "python", timeout=2)
        assert not timeout.success and timeout.outcome == "timeout", timeout
    finally:
        await sandbox.close()


@pytest.mark.skipif(os.environ.get("BOUNTYCODE_RUN_DOCKER_FIXTURES") != "1",
                    reason="requires actual Docker daemon, explicitly enabled in isolated CI")
@pytest.mark.asyncio
@pytest.mark.parametrize("language", list(FIXTURES))
async def test_actual_protected_batch_uses_isolated_judge_and_redacts_cases(monkeypatch, language):
    from app.services import code_executor, docker_sandbox
    sandbox = DockerSandbox()
    engine = code_executor.CodeExecutionEngine.__new__(code_executor.CodeExecutionEngine)
    engine.execute_code = AsyncMock(side_effect=AssertionError("private cases must not reach fallback"))
    monkeypatch.setattr(docker_sandbox, "get_docker_sandbox", lambda: sandbox)
    monkeypatch.setattr(code_executor, "get_settings", lambda: SimpleNamespace(
        DOCKER_SANDBOX_ENABLED=True, DOCKER_SANDBOX_NETWORK_DISABLED=True,
        DOCKER_SANDBOX_READ_ONLY_ROOTFS=True))
    try:
        result = await engine.execute_against_test_cases(FIXTURES[language][0], language, [
            {"input":"21\n", "expected":"42", "is_hidden":False},
            {"input":"731\n", "expected":"1462", "is_hidden":True},
            {"input":"914\n", "expected":"1849", "is_hidden":True},
        ], protected=True, timeout=20)
        assert result["success"] and result["passed_count"] == 2 and result["score"] == 66.7, result
        assert all(row["input"] == row["expected"] == row["actual"] == "[HIDDEN]"
                   for row in result["results"][1:])
        engine.execute_code.assert_not_awaited()
    finally:
        await sandbox.close()


# Existing CI Docker gate validates typed function grading as well as stdin/stdout.
@pytest.mark.skipif(os.environ.get("BOUNTYCODE_RUN_DOCKER_FIXTURES")!="1",reason="actual Docker required")
@pytest.mark.asyncio
@pytest.mark.parametrize("language",list(FUNCTION_FIXTURES))
async def test_actual_docker_typed_function_batch(language,monkeypatch):
    from app.services import code_executor,docker_sandbox
    sandbox=docker_sandbox.DockerSandbox()
    monkeypatch.setattr(docker_sandbox,"get_docker_sandbox",lambda:sandbox)
    monkeypatch.setattr(code_executor,"get_settings",lambda:SimpleNamespace(
        DOCKER_SANDBOX_ENABLED=True,DOCKER_SANDBOX_NETWORK_DISABLED=True,DOCKER_SANDBOX_READ_ONLY_ROOTFS=True))
    engine=code_executor.CodeExecutionEngine.__new__(code_executor.CodeExecutionEngine)
    engine.execute_code=AsyncMock(side_effect=AssertionError("protected fallback"))
    try:
        outcome=await engine.execute_against_test_cases(FUNCTION_FIXTURES[language],language,CASES,
            function_name="total",function_contract=CONTRACT,protected=True,timeout=20)
        assert outcome["success"] and outcome["passed_count"]==2,outcome
        assert all(row["input"]==row["expected"]==row["actual"]=="[HIDDEN]" for row in outcome["results"][1:])
        engine.execute_code.assert_not_awaited()
    finally:
        await sandbox.close()


@pytest.mark.asyncio
@pytest.mark.skipif(os.environ.get("BOUNTYCODE_RUN_DOCKER_FIXTURES") != "1",
                    reason="requires an actual isolated Docker runtime")
async def test_actual_docker_python_trace_observes_executed_lines(monkeypatch):
    from app.services import code_tracer, docker_sandbox
    from app.config import get_settings
    sandbox = DockerSandbox()
    monkeypatch.setenv("BOUNTYCODE_PYTHON_TRACE_ENABLED", "1")
    monkeypatch.setattr(get_settings(), "DOCKER_SANDBOX_ENABLED", True)
    monkeypatch.setattr(docker_sandbox, "get_docker_sandbox", lambda: sandbox)
    try:
        code = "total = 0\nfor i in range(3):\n    total += i\nprint(total)"
        result = await code_tracer.isolated_execution_trace(code, "python")
        assert result["success"] and result["output"] == "3", result
        assert [s["line"] for s in result["steps"]].count(3) == 3
        assert any(s["variables"].get("total") == "3" for s in result["steps"])
        assert result["trace_integrity"] == "student_process_untrusted"
        assert result["mastery_eligible"] is False and not result["truncated"]
        assert not (await code_tracer.isolated_execution_trace(code, "java"))["success"]
    finally:
        await sandbox.close()
