import asyncio
import logging
from typing import Dict, Any, List, Optional
from app.services.job_queue import JobQueue, Job, JobType, JobStatus, get_job_queue
from app.services.docker_sandbox import get_docker_sandbox, SandboxResult, LANGUAGE_CONFIGS
from app.services.code_executor import CodeExecutionEngine
from app.services.compiler_diagnostics import attach_practice_diagnostics
from app.services.websocket_manager import get_connection_manager, WSEvents, MessageType
from app.services.request_metrics import metrics as request_metrics
from app.services.structured_logging import get_logger
from app.config import get_settings
from datetime import datetime, timezone

logger = get_logger(__name__)
settings = get_settings()


class CodeExecutionWorker:
    """Worker that processes code execution jobs from the queue."""

    def __init__(self, job_queue: JobQueue):
        self.job_queue = job_queue
        self.sandbox = get_docker_sandbox()
        self.engine = CodeExecutionEngine()
        self.ws_manager = get_connection_manager()
        self._running = False

        # Register handlers
        self.job_queue.register_handler(JobType.CODE_EXECUTION, self._handle_code_execution)
        self.job_queue.register_handler(JobType.TEST_CASES, self._handle_test_cases)
        self.job_queue.register_handler(JobType.EXECUTION_TRACE, self._handle_execution_trace)

    async def start(self):
        """Start the worker."""
        self._running = True
        await self.job_queue.start_consuming()
        logger.info("CodeExecutionWorker started")

    async def stop(self):
        """Stop the worker."""
        self._running = False
        await self.job_queue.close()
        await self.sandbox.close()
        await self.engine.close()
        logger.info("CodeExecutionWorker stopped")

    async def _handle_code_execution(self, job: Job) -> Dict[str, Any]:
        """Handle single code execution job."""
        payload = job.payload
        code = payload.get("code", "")
        language = payload.get("language", "python")
        stdin = payload.get("stdin", "")
        timeout = payload.get("timeout", 5)

        # Notify user via WebSocket
        if job.user_id:
            await self.ws_manager.send_personal(job.user_id, WSEvents.job_started(job.id, "code_execution"))
            await self.ws_manager.send_personal(job.user_id, WSEvents.job_progress(job.id, 10, "starting_sandbox"))

        try:
            # Try Docker sandbox first if enabled
            if settings.DOCKER_SANDBOX_ENABLED and language.lower() in LANGUAGE_CONFIGS:
                if job.user_id:
                    await self.ws_manager.send_personal(job.user_id, WSEvents.job_progress(job.id, 30, "running_docker"))
                
                result = await self.sandbox.execute(code, language, stdin, timeout)
                response = await attach_practice_diagnostics(self._sandbox_result_to_dict(result), code, language)
                if job.user_id:
                    await self.ws_manager.send_personal(job.user_id, WSEvents.job_completed(job.id, response))
                return response

            # Fallback to Piston API
            if job.user_id:
                await self.ws_manager.send_personal(job.user_id, WSEvents.job_progress(job.id, 50, "running_piston"))

            result = await self.engine.execute_code(code, language, stdin, timeout)
            response = await attach_practice_diagnostics(result, code, language)
            if job.user_id:
                await self.ws_manager.send_personal(job.user_id, WSEvents.job_completed(job.id, response))
            return response

        except Exception as e:
            logger.error("Code execution failed for job %s", job.id)
            response = await attach_practice_diagnostics({
                "success": False, "outcome": "infrastructure_failure",
                "error": "Execution unavailable; please retry.", "language": language,
            }, code, language)
            if job.user_id:
                await self.ws_manager.send_personal(job.user_id, WSEvents.job_completed(job.id, response))
            return response

    async def _handle_test_cases(self, job: Job) -> Dict[str, Any]:
        """Use the canonical batch grader; no local oracle or duplicate score writer."""
        payload = job.payload
        language = payload.get("language", "python")
        try:
            if job.user_id:
                await self.ws_manager.send_personal(job.user_id, WSEvents.job_started(job.id, "test_cases"))

            docker_gate = asyncio.Semaphore(1)

            async def run_case(code, lang, stdin, timeout):
                if settings.DOCKER_SANDBOX_ENABLED and lang.lower() in LANGUAGE_CONFIGS:
                    async with docker_gate:
                        return self._sandbox_result_to_dict(await self.sandbox.execute(code, lang, stdin, timeout))
                return await self.engine.execute_code(code, lang, stdin, timeout)

            result = await self.engine.execute_against_test_cases(
                payload.get("code", ""), language, payload.get("test_cases", []),
                function_name=payload.get("function_name", ""),
                timeout=payload.get("timeout", 5), execute_case=run_case,
            )
            if job.user_id:
                await self.ws_manager.send_personal(job.user_id, WSEvents.job_completed(job.id, result))
            return result
        except Exception:
            logger.error("Test cases execution failed for job %s", job.id)
            return {"success": False, "all_passed": False,
                    "error": "Grading unavailable; no score recorded. Please retry."}

    async def _handle_execution_trace(self, job: Job) -> Dict[str, Any]:
        """Handle execution trace generation job."""
        payload = job.payload
        code = payload.get("code", "")
        language = payload.get("language", "python")
        stdin = payload.get("stdin", "")

        if job.user_id:
            await self.ws_manager.send_personal(job.user_id, WSEvents.job_started(job.id, "execution_trace"))
            await self.ws_manager.send_personal(job.user_id, WSEvents.job_progress(job.id, 20, "generating_trace"))

        try:
            trace = await self.engine.generate_execution_trace(code, language, stdin)
            
            if job.user_id:
                await self.ws_manager.send_personal(job.user_id, WSEvents.job_completed(job.id, trace))
            
            return trace
        except Exception as e:
            logger.error("Execution trace failed for job %s (%s)", job.id, type(e).__name__)
            error_result = {
                "success": False,
                "error": f"Trace generation failed: {str(e)}",
            }
            if job.user_id:
                await self.ws_manager.send_personal(job.user_id, WSEvents.job_failed(job.id, str(e)))
            return error_result

    def _sandbox_result_to_dict(self, result: SandboxResult) -> Dict[str, Any]:
        return {
            "success": result.success,
            "outcome": result.outcome,
            "exit_code": result.exit_code,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "compile_error": result.compile_error,
            "language": result.language,
            "execution_time": result.execution_time,
            "memory_usage": result.memory_usage,
            "error": result.error,
        }

    @staticmethod
    def _normalize_text(value: str) -> str:
        return "\n".join(line.rstrip() for line in (value or "").strip().splitlines())


# Global worker instance
_worker: Optional[CodeExecutionWorker] = None


async def init_code_execution_worker() -> CodeExecutionWorker:
    """Initialize and start the code execution worker."""
    global _worker
    queue = get_job_queue()
    _worker = CodeExecutionWorker(queue)
    await _worker.start()
    return _worker


async def close_code_execution_worker():
    """Stop the code execution worker."""
    global _worker
    if _worker:
        await _worker.stop()
        _worker = None