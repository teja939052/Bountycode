from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Literal
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_session
from app.models.operations import AnalyticsEvent
from app.middleware.auth import get_current_user, optional_get_current_user
from app.services.code_executor import CodeExecutionEngine
from app.services.job_queue import get_job_queue, Job, JobType, JobStatus
from app.services.websocket_manager import get_connection_manager, WSEvents
from app.config import get_settings
from app.services.feature_flags import is_feature_enabled

router = APIRouter(prefix="/api/v1/compiler", tags=["compiler"])
engine = CodeExecutionEngine(user_id="system")
job_queue = get_job_queue()
ws_manager = get_connection_manager()
settings = get_settings()

SUPPORTED_LANGUAGE_IDS = set(engine.SUPPORTED_LANGUAGES.keys())


class ExecuteCodeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=120000)
    language: str = Field(..., min_length=1, max_length=32)
    stdin: Optional[str] = Field(default="", max_length=50000)
    timeout: Optional[int] = Field(default=5, ge=1, le=30)
    async_mode: bool = Field(default=False, description="Run asynchronously via job queue")

    def model_post_init(self, __context) -> None:
        if self.language.lower() not in SUPPORTED_LANGUAGE_IDS:
            raise ValueError(
                f"Language '{self.language}' not supported. "
                f"Valid: {', '.join(sorted(SUPPORTED_LANGUAGE_IDS))}"
            )


class ExecuteTestCasesRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=120000)
    language: str = Field(..., min_length=1, max_length=32)
    test_cases: List[dict] = Field(default_factory=list, max_length=50)
    timeout: Optional[int] = Field(default=5, ge=1, le=30)
    async_mode: bool = Field(default=False, description="Run asynchronously via job queue")
    function_name: str = Field(default="", max_length=64, description="Entry function for function-call grading")

    def model_post_init(self, __context) -> None:
        if self.language.lower() not in SUPPORTED_LANGUAGE_IDS:
            raise ValueError(
                f"Language '{self.language}' not supported. "
                f"Valid: {', '.join(sorted(SUPPORTED_LANGUAGE_IDS))}"
            )


class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class CompilerTelemetryRequest(BaseModel):
    """Small, code-free practice telemetry record.

    This records only the route/language/path and timing. Source, stdin and
    compiler output never enter analytics storage.
    """

    language: Literal["c", "cpp", "python", "java"]
    engine: Literal["quick", "full", "server"]
    duration_ms: float = Field(..., ge=0, le=300000)
    lesson_path: str = Field(default="/compiler", min_length=1, max_length=255)
    success: bool = False
    quick_candidate: bool = False
    fallback_reason: Optional[Literal["not_ready", "runtime_error", "timeout"]] = None


@router.post("/telemetry", status_code=202)
async def record_compiler_telemetry(
    req: CompilerTelemetryRequest,
    session: AsyncSession = Depends(get_session),
    user=Depends(optional_get_current_user),
):
    """Record compiler path and timing without storing source, stdin or output."""
    try:
        user_id = UUID(str(user["id"])) if user and user.get("id") else None
        session.add(AnalyticsEvent(
            user_id=user_id,
            event_type="compiler_practice_run",
            properties={
                "language": req.language,
                "engine": req.engine,
                "duration_ms": round(req.duration_ms),
                "lesson_path": req.lesson_path,
                "success": req.success,
                "quick_candidate": req.quick_candidate,
                "fallback_reason": req.fallback_reason,
            },
        ))
        await session.commit()
        return {"recorded": True}
    except Exception:
        await session.rollback()
        return {"recorded": False}


@router.post("/execute")
async def execute_code(req: ExecuteCodeRequest, user=Depends(get_current_user)):
    # Kill switch: operators can disable code execution instantly (admin, billing, etc.)
    # without a deploy. Set the "compiler" flag disabled to serve this 503.
    if not is_feature_enabled("compiler"):
        raise HTTPException(
            status_code=503,
            detail="Code execution is temporarily unavailable. Your saved work is safe. Please try again shortly.",
        )

    # Always cap the runtime timeout to the configured ceiling so a malicious or
    # malformed request can't pin a worker for minutes.
    max_timeout = settings.SANDBOX_TIMEOUT if not (req.async_mode or settings.DOCKER_SANDBOX_ENABLED) else settings.PISTON_TIMEOUT
    timeout = max(1, min(req.timeout or 5, max_timeout))

    if req.async_mode or settings.DOCKER_SANDBOX_ENABLED:
        # Async execution via job queue
        job = Job(
            type=JobType.CODE_EXECUTION,
            payload={
                "code": req.code,
                "language": req.language,
                "stdin": req.stdin or "",
                "timeout": timeout,
            },
            user_id=user["id"],
            priority=5,
        )
        job_id = await job_queue.enqueue(job)
        return {"job_id": job_id, "status": "queued", "message": "Execution queued. Connect to WebSocket for real-time updates."}
    else:
        # Synchronous execution (legacy)
        result = await engine.execute_code(
            code=req.code,
            language=req.language,
            stdin=req.stdin or "",
            timeout=timeout,
        )
        return result


@router.post("/execute-test-cases")
async def execute_test_cases(req: ExecuteTestCasesRequest, user=Depends(get_current_user)):
    if not is_feature_enabled("compiler"):
        raise HTTPException(
            status_code=503,
            detail="Code execution is temporarily unavailable. Your saved work is safe. Please try again shortly.",
        )

    if not req.test_cases:
        raise HTTPException(status_code=400, detail="No test cases provided")
    if len(req.test_cases) > 50:
        raise HTTPException(status_code=400, detail="Too many test cases")

    max_timeout = settings.SANDBOX_TIMEOUT if not (req.async_mode or settings.DOCKER_SANDBOX_ENABLED) else settings.PISTON_TIMEOUT
    timeout = max(1, min(req.timeout or 5, max_timeout))

    if req.async_mode or settings.DOCKER_SANDBOX_ENABLED:
        # Async execution via job queue
        job = Job(
            type=JobType.TEST_CASES,
            payload={
                "code": req.code,
                "language": req.language,
                "test_cases": req.test_cases,
                "timeout": timeout,
                "function_name": req.function_name or "",
            },
            user_id=user["id"],
            priority=5,
        )
        job_id = await job_queue.enqueue(job)
        return {"job_id": job_id, "status": "queued", "message": "Test execution queued. Connect to WebSocket for real-time updates."}
    else:
        # Synchronous execution (legacy)
        return await engine.execute_against_test_cases(
            source_code=req.code,
            language=req.language,
            test_cases=req.test_cases,
            function_name=getattr(req, "function_name", "") or "",
        )


@router.get("/job/{job_id}")
async def get_job_status(job_id: str, user=Depends(get_current_user)):
    """Poll for job status (fallback for non-WebSocket clients)."""
    # In a full implementation, this would check Redis or a job status store
    # For now, return a placeholder
    return {"job_id": job_id, "status": "unknown", "message": "Use WebSocket for real-time status"}


@router.get("/languages")
async def get_supported_languages():
    return {
        "languages": engine.get_supported_languages()
    }


class StarterCodeRequest(BaseModel):
    """Request to generate starter code for a specific language."""
    signature: str = Field(..., description="Python function signature")
    language: str = Field(..., min_length=1, max_length=32, description="Target language")

    def model_post_init(self, __context) -> None:
        if self.language.lower() not in SUPPORTED_LANGUAGE_IDS:
            raise ValueError(
                f"Language '{self.language}' not supported. "
                f"Supported: {', '.join(sorted(SUPPORTED_LANGUAGE_IDS))}"
            )
        self.language = self.language.lower()


@router.post("/starter-code")
async def generate_starter_code(req: StarterCodeRequest):
    """Generate starter code for a given language from a Python signature."""
    from app.services.code_executor import CodeExecutionEngine
    code = CodeExecutionEngine.generate_starter_code(req.signature, req.language)
    return {"language": req.language, "code": code, "signature": req.signature}


class BoilerplateRequest(BaseModel):
    language: str = Field(..., min_length=1, max_length=32)
    topics: List[str] = Field(default_factory=list, max_length=10)

    def model_post_init(self, __context) -> None:
        if self.language.lower() not in SUPPORTED_LANGUAGE_IDS:
            raise ValueError(
                f"Language '{self.language}' not supported. "
                f"Valid: {', '.join(sorted(SUPPORTED_LANGUAGE_IDS))}"
            )


@router.post("/boilerplate")
async def get_boilerplate(req: BoilerplateRequest):
    """Get starter code boilerplate for a language and problem type."""
    boilerplate = engine.get_problem_boilerplate(req.language, req.topics)
    return {"boilerplate": boilerplate}


class TraceCodeRequest(BaseModel):
    code: str = Field(..., min_length=1, max_length=120000)
    language: str = Field(..., min_length=1, max_length=32)
    stdin: Optional[str] = Field(default="", max_length=50000)

    def model_post_init(self, __context) -> None:
        if self.language.lower() not in SUPPORTED_LANGUAGE_IDS:
            raise ValueError(
                f"Language '{self.language}' not supported. "
                f"Valid: {', '.join(sorted(SUPPORTED_LANGUAGE_IDS))}"
            )


@router.post("/trace")
async def trace_code_execution(req: TraceCodeRequest, user=Depends(get_current_user)):
    """Generate an execution trace without running code in the API process."""
    if req.language.lower() == "python":
        # Both the synchronous AST tracer and queued trace worker previously
        # reached in-process exec(). Do not route Python to either path.
        raise HTTPException(
            status_code=503,
            detail="Python tracing is temporarily disabled until an isolated execution worker is available.",
        )
    if settings.DOCKER_SANDBOX_ENABLED:
        job = Job(
            type=JobType.EXECUTION_TRACE,
            payload={
                "code": req.code,
                "language": req.language,
                "stdin": req.stdin or "",
            },
            user_id=user["id"],
            priority=3,
        )
        job_id = await job_queue.enqueue(job)
        return {"job_id": job_id, "status": "queued", "message": "Trace generation queued."}
    else:
        return await engine.generate_execution_trace(
            code=req.code,
            language=req.language,
            stdin=req.stdin or "",
        )



class SourceAnalysisRequest(BaseModel):
    structure: bool = False
    code: str = Field(..., min_length=1, max_length=20000)
    language: str = Field(..., min_length=1, max_length=32)


@router.post("/source-analysis")
async def source_analysis(req: SourceAnalysisRequest, user=Depends(get_current_user)):
    """Static source landmarks only; no queue, execution or AI fallback."""
    from app.services.source_analysis import inspect_source, inspect_structure
    if req.structure:
        from starlette.concurrency import run_in_threadpool
        return await run_in_threadpool(inspect_structure, req.code, req.language.lower())
    return inspect_source(req.code, req.language.lower())
