"""Exercise blocking Docker SDK lifecycle without claiming live isolation."""
import asyncio
import threading
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.services.docker_sandbox import DockerSandbox


@pytest.mark.asyncio
@pytest.mark.parametrize("cancellations", [1, 2])
async def test_cancel_during_blocking_container_creation_removes_late_container(cancellations):
    started = threading.Event()
    finish = threading.Event()
    container = Mock()

    def create(**config):
        started.set()
        assert config["network_disabled"] and config["read_only"]
        assert finish.wait(timeout=5)
        return container

    client = SimpleNamespace(containers=SimpleNamespace(run=create))
    task = asyncio.create_task(DockerSandbox()._run_in_container(
        client, "fixture", "fixture", "/workspace", {}, timeout=1))
    try:
        assert await asyncio.to_thread(started.wait, 3)
        for _ in range(cancellations):
            task.cancel()
            await asyncio.sleep(0)
        assert not task.done()  # wait for the SDK to return the cleanup handle
        finish.set()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, timeout=5)
        container.remove.assert_called_once_with(force=True)
        container.wait.assert_not_called()
    finally:
        finish.set()
        if not task.done():
            task.cancel()


@pytest.mark.asyncio
async def test_cancel_after_container_created_removes_container():
    waiting = threading.Event()
    finish = threading.Event()
    container = Mock()

    def wait(**kwargs):
        waiting.set()
        assert finish.wait(timeout=5)
        return {"StatusCode": 0}

    container.wait.side_effect = wait
    container.logs.return_value = iter(())
    container.remove.side_effect = lambda **kwargs: finish.set()
    client = SimpleNamespace(containers=SimpleNamespace(run=Mock(return_value=container)))
    task = asyncio.create_task(DockerSandbox()._run_in_container(
        client, "fixture", "fixture", "/workspace", {}, timeout=3))
    try:
        assert await asyncio.to_thread(waiting.wait, 3)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, timeout=5)
        container.remove.assert_called_once_with(force=True)
    finally:
        finish.set()
        if not task.done():
            task.cancel()
