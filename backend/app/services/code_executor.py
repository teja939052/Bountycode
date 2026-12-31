import httpx
import asyncio
import time
import re
from typing import Dict, Any, List, Optional
from app.services.request_metrics import metrics as request_metrics
from app.services.circuit_breaker import compiler_breaker
from app.services.code_tracer import TRACE_UNAVAILABLE_MESSAGE
from app.services.compiler_result import normalize_piston_response, case_projection, aggregate_cases


# ─── Multi-language helper functions ────────────────────────────────

def _convert_params_java(params: str) -> str:
    if not params:
        return ""
    result = []
    for param in params.split(","):
        param = param.strip()
        if ":" in param:
            name, ptype = param.split(":", 1)
            name, ptype = name.strip(), ptype.strip()
            if ptype == "int":
                result.append(f"int {name}")
            elif ptype == "str":
                result.append(f"String {name}")
            elif ptype == "bool":
                result.append(f"boolean {name}")
            elif ptype == "list":
                result.append(f"int[] {name}")
            elif ptype == "dict":
                result.append(f"java.util.Map<String, Integer> {name}")
            else:
                result.append(f"int {name}")
        else:
            result.append(f"int {param}")
    return ", ".join(result)


def _convert_params_cpp(params: str) -> str:
    if not params:
        return ""
    result = []
    for param in params.split(","):
        param = param.strip()
        if ":" in param:
            name, ptype = param.split(":", 1)
            name, ptype = name.strip(), ptype.strip()
            if ptype == "int":
                result.append(f"int {name}")
            elif ptype == "str":
                result.append(f"string {name}")
            elif ptype == "bool":
                result.append(f"bool {name}")
            elif ptype == "list":
                result.append(f"vector<int> {name}")
            elif ptype == "dict":
                result.append(f"map<string, int> {name}")
            else:
                result.append(f"int {name}")
        else:
            result.append(f"int {param}")
    return ", ".join(result)


def _convert_params_c(params: str) -> str:
    if not params:
        return ""
    result = []
    for param in params.split(","):
        param = param.strip()
        if ":" in param:
            name, ptype = param.split(":", 1)
            name, ptype = name.strip(), ptype.strip()
            if ptype == "int":
                result.append(f"int {name}")
            elif ptype == "str":
                result.append(f"char* {name}")
            elif ptype == "bool":
                result.append(f"bool {name}")
            elif ptype == "list":
                result.append(f"int* {name}")
            elif ptype == "dict":
                result.append(f"struct Dict* {name}")
            else:
                result.append(f"int {name}")
        else:
            result.append(f"int {param}")
    return ", ".join(result)


def _convert_return_java(return_type: str) -> str:
    return {"int": "int", "str": "String", "bool": "boolean", "list": "int[]", "dict": "java.util.Map<String, Integer>"}.get(return_type, "int")


def _convert_return_cpp(return_type: str) -> str:
    return {"int": "int", "str": "string", "bool": "bool", "list": "vector<int>", "dict": "map<string, int>"}.get(return_type, "int")


def _convert_return_c(return_type: str) -> str:
    return {"int": "int", "str": "char*", "bool": "bool", "list": "int*", "dict": "struct Dict*"}.get(return_type, "int")


def _default_return(return_type: str) -> str:
    return {"int": "0", "str": '""', "bool": "false", "list": "null", "dict": "null"}.get(return_type, "0")


# Circuit breaker — now uses async-safe CircuitBreaker class
# compiler_breaker imported at top of file


from app.config import get_settings
from app.services.local_sandbox import execute_local, LOCAL_LANGUAGES
from app.services.remote_fallbacks import execute_remote_fallback


class CodeExecutionEngine:
    """
    Production code execution engine using Piston API.
    Executes code in isolated sandbox environment.
    """

    MAX_CODE_LENGTH = 120_000
    MAX_TIMEOUT = 30
    MAX_TEST_CASES = 50

    def __init__(self, user_id: str = None):
        self._client: Optional[httpx.AsyncClient] = None
        self._client_lock = None
        self._semaphore = None
        settings = get_settings()
        self._piston_url = settings.PISTON_API_URL
        self._piston_headers = (
            {"Authorization": settings.PISTON_API_KEY} if settings.PISTON_API_KEY else {}
        )

    SUPPORTED_LANGUAGES = {
        "python": {"language": "python", "version": "3.10.0", "extension": "py"},
        "javascript": {"language": "javascript", "version": "18.15.0", "extension": "js"},
        "typescript": {"language": "typescript", "version": "5.0.3", "extension": "ts"},
        "java": {"language": "java", "version": "15.0.2", "extension": "java"},
        "cpp": {"language": "c++", "version": "10.2.0", "extension": "cpp"},
        "c": {"language": "c", "version": "10.2.0", "extension": "c"},
        "go": {"language": "go", "version": "1.16.2", "extension": "go"},
        "rust": {"language": "rust", "version": "1.68.2", "extension": "rs"},
        "ruby": {"language": "ruby", "version": "3.0.1", "extension": "rb"},
        "php": {"language": "php", "version": "8.2.3", "extension": "php"},
        "swift": {"language": "swift", "version": "5.3.3", "extension": "swift"},
        "kotlin": {"language": "kotlin", "version": "1.8.20", "extension": "kt"},
    }

    BOILERPLATES = {
        "python": {
            "general": '''def solution():
    # Your code here
    pass

if __name__ == "__main__":
    print(solution())''',
            "class": '''class Solution:
    def solve(self, nums):
        # Your code here
        pass''',
            "input": '''import sys

def solution():
    # Read input from stdin
    # Process
    # Return output
    pass

print(solution())''',
            "linked_list": '''class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next

class Solution:
    def solve(self, head):
        # Your code here
        pass''',
            "binary_tree": '''class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right

class Solution:
    def solve(self, root):
        # Your code here
        pass''',
            "graph": '''from collections import deque, defaultdict

class Solution:
    def solve(self, graph):
        # Your code here
        pass''',
            "dp": '''def solution(n):
    # Your code here
    # Use dynamic programming
    pass

if __name__ == "__main__":
    print(solution(int(input())))''',
        },
        "javascript": {
            "general": '''function solution() {
    // Your code here
}

console.log(solution());''',
            "class": '''class Solution {
    solve(nums) {
        // Your code here
    }
}''',
            "linked_list": '''class ListNode {
    constructor(val, next = null) {
        this.val = val;
        this.next = next;
    }
}

class Solution {
    solve(head) {
        // Your code here
    }
}''',
            "binary_tree": '''class TreeNode {
    constructor(val, left = null, right = null) {
        this.val = val;
        this.left = left;
        this.right = right;
    }
}

class Solution {
    solve(root) {
        // Your code here
    }
}''',
        },
        "java": {
            "general": '''public class Main {
    public static void main(String[] args) {
        // Your code here
    }
}''',
            "class": '''class Solution {
    public int[] solve(int[] nums) {
        // Your code here
        return nums;
    }
}''',
            "linked_list": '''class ListNode {
    int val;
    ListNode next;
    ListNode(int val) { this.val = val; }
}

class Solution {
    public ListNode solve(ListNode head) {
        // Your code here
        return head;
    }
}''',
            "binary_tree": '''class TreeNode {
    int val;
    TreeNode left, right;
    TreeNode(int val) { this.val = val; }
}

class Solution {
    public int solve(TreeNode root) {
        // Your code here
        return 0;
    }
}''',
        },
        "cpp": {
            "general": '''#include <iostream>
#include <vector>
using namespace std;

int main() {
    // Your code here
    return 0;
}''',
            "class": '''class Solution {
public:
    vector<int> solve(vector<int>& nums) {
        // Your code here
        return nums;
    }
};''',
            "linked_list": '''struct ListNode {
    int val;
    ListNode* next;
    ListNode(int x) : val(x), next(nullptr) {}
};

class Solution {
public:
    ListNode* solve(ListNode* head) {
        // Your code here
        return head;
    }
};''',
            "binary_tree": '''struct TreeNode {
    int val;
    TreeNode *left, *right;
    TreeNode(int x) : val(x), left(nullptr), right(nullptr) {}
};

class Solution {
public:
    int solve(TreeNode* root) {
        // Your code here
        return 0;
    }
};''',
        },
        "go": {
            "general": '''package main

import "fmt"

func main() {
    // Your code here
}''',
        },
        "rust": {
            "general": '''fn main() {
    // Your code here
}''',
        },
        "c": {
            "general": '''#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main() {
    // Your code here
    return 0;
}''',
            "class": '''#include <stdio.h>
#include <stdlib.h>

int solution(int* nums, int numsSize) {
    // Your code here
    return 0;
}''',
            "function": '''#include <stdio.h>

int solution(int n) {
    // Your code here
    return 0;
}

int main() {
    int n;
    scanf("%d", &n);
    printf("%d", solution(n));
    return 0;
}''',
        },
    }

    @staticmethod
    def generate_starter_code(signature: str, language: str = "python") -> str:
        """Generate starter code for a given language from a Python signature.

        Args:
            signature: Python function signature like "def two_sum(nums: list, target: int) -> list:"
            language: Target language (python, java, cpp, c)

        Returns:
            Starter code string for the target language.
        """
        import re
        match = re.search(r'def\s+(\w+)\s*\(([^)]*)\)\s*(?:->\s*(\w+))?', signature)
        if not match:
            return CodeExecutionEngine.BOILERPLATES.get(language, {}).get("general", "")

        func_name = match.group(1)
        params = match.group(2).strip()
        return_type = match.group(3) or "int"

        if language == "python":
            return f"def {func_name}({params}):\n    # Your code here\n    pass"
        elif language == "java":
            java_params = _convert_params_java(params)
            java_return = _convert_return_java(return_type)
            return f"public class Main {{\n    public static {java_return} {func_name}({java_params}) {{\n        // Your code here\n        return {_default_return(return_type)};\n    }}\n}}"
        elif language == "cpp":
            cpp_params = _convert_params_cpp(params)
            cpp_return = _convert_return_cpp(return_type)
            return f"#include <iostream>\n#include <vector>\nusing namespace std;\n\n{cpp_return} {func_name}({cpp_params}) {{\n    // Your code here\n    return {_default_return(return_type)};\n}}\n\nint main() {{\n    // Test your function\n    return 0;\n}}"
        elif language == "c":
            c_params = _convert_params_c(params)
            c_return = _convert_return_c(return_type)
            return f"#include <stdio.h>\n#include <stdlib.h>\n\n{c_return} {func_name}({c_params}) {{\n    // Your code here\n    return {_default_return(return_type)};\n}}\n\nint main() {{\n    // Test your function\n    return 0;\n}}"
        return signature

    async def execute_code(
        self,
        code: str,
        language: str,
        stdin: str = "",
        timeout: int = 5,
    ) -> Dict[str, Any]:
        """
        Execute code in isolated sandbox via Piston API.
        Returns compilation status, runtime output, and errors.
        """
        if len(code or "") > self.MAX_CODE_LENGTH:
            await request_metrics.record("compiler", "failure", error="Code too large")
            return {
                "success": False,
                "error": f"Code too large. Maximum allowed size is {self.MAX_CODE_LENGTH} characters.",
            }

        if not await self._check_circuit_breaker():
            await request_metrics.record("compiler", "failure", error="Circuit breaker open")
            return {
                "success": False,
                "error": "Compiler temporarily unavailable. Please retry in a moment.",
            }

        lang = language.lower()
        if lang not in self.SUPPORTED_LANGUAGES:
            await request_metrics.record("compiler", "failure", error=f"Unsupported language: {language}")
            return {
                "success": False,
                "error": f"Language '{language}' not supported",
                "supported_languages": list(self.SUPPORTED_LANGUAGES.keys()),
            }

        timeout = max(1, min(int(timeout or 5), self.MAX_TIMEOUT))
        lang_config = self.SUPPORTED_LANGUAGES[lang]
        filename = "Main.java" if lang == "java" else f"main.{lang_config['extension']}"

        payload = {
            "language": lang_config["language"],
            "version": lang_config["version"],
            "files": [{"name": filename, "content": code}],
            "stdin": stdin,
            "run_timeout": min(timeout * 1000, 3000),
            "compile_timeout": min(timeout * 1000, 10000),
        }

        started = time.perf_counter()
        try:
            client = await self._get_client()
            semaphore = await self._get_semaphore()

            async with semaphore:
                response = await client.post(self._piston_url, json=payload, headers=self._piston_headers)

                if response.status_code != 200:
                    await self._record_failure()
                    await request_metrics.record(
                        "compiler",
                        "failure",
                        duration_ms=(time.perf_counter() - started) * 1000,
                        error=f"Piston API error: {response.status_code}",
                    )
                    error_message = f"Piston API error: {response.status_code}"
                    if response.status_code == 401 and not self._piston_headers:
                        error_message = (
                            "Piston API rejected the request (401). Set PISTON_API_KEY in backend/.env "
                            "(get a free key from the Piston Discord server) or self-host Piston via Docker."
                        )
                    fallback = await self._try_fallback(language, code, stdin, timeout)
                    if fallback:
                        return fallback
                    return {
                        "success": False,
                        "error": error_message,
                    }

                try:
                    result = response.json()
                except Exception:
                    await self._record_failure()
                    await request_metrics.record(
                        "compiler",
                        "failure",
                        duration_ms=(time.perf_counter() - started) * 1000,
                        error="Invalid JSON from Piston",
                    )
                    fallback = await self._try_fallback(language, code, stdin, timeout)
                    if fallback:
                        return fallback
                    return {
                        "success": False,
                        "error": "Piston API returned invalid JSON",
                    }

            normalized, provider_healthy = normalize_piston_response(result, language)
            if not provider_healthy:
                await self._record_failure()
                await request_metrics.record(
                    "compiler", "failure",
                    duration_ms=(time.perf_counter() - started) * 1000,
                    error="Incomplete compiler result",
                )
                fallback = await self._try_fallback(language, code, stdin, timeout)
                return fallback or normalized

            # A valid compiler response can be a failed student program.
            # Do not open the infrastructure circuit breaker on normal code errors.
            await self._record_success()
            await request_metrics.record(
                "compiler",
                "success" if normalized["success"] else "failure",
                duration_ms=(time.perf_counter() - started) * 1000,
                error=None if normalized["success"] else "Program did not complete successfully",
            )
            return normalized

        except httpx.TimeoutException:
            await self._record_failure()
            await request_metrics.record("compiler", "failure", duration_ms=(time.perf_counter() - started) * 1000, error="Timeout")
            fallback = await self._try_fallback(language, code, stdin, timeout)
            if fallback:
                return fallback
            return {
                "success": False,
                "error": "Compiler service did not respond in time. Please retry.",
            }
        except httpx.RequestError as e:
            await self._record_failure()
            await request_metrics.record("compiler", "failure", duration_ms=(time.perf_counter() - started) * 1000, error="Compiler network request failed")
            fallback = await self._try_fallback(language, code, stdin, timeout)
            if fallback:
                return fallback
            return {
                "success": False,
                "error": "Compiler network unavailable. Please retry.",
            }
        except Exception as e:
            await self._record_failure()
            await request_metrics.record("compiler", "failure", duration_ms=(time.perf_counter() - started) * 1000, error="Compiler execution request failed")
            return {
                "success": False,
                "error": "Compiler request failed. Please retry.",
            }

    async def execute_against_test_cases(
        self,
        source_code: str,
        language: str,
        test_cases: List[Dict[str, str]],
        function_name: str = "",
        *,
        timeout: int = 5,
        execute_case=None,
        protected: bool = False,
        function_contract: Optional[dict] = None,
    ) -> Dict[str, Any]:
        """Grade stdin/stdout cases using one aggregation path for sync and queued runs."""
        if not test_cases or len(test_cases) > self.MAX_TEST_CASES:
            return {"success": False, "all_passed": False, "error": "Invalid grading case count"}
        if any(not isinstance(case, dict) for case in test_cases):
            return {"success": False, "all_passed": False, "error": "Invalid grading case"}
        if language.lower() not in self.SUPPORTED_LANGUAGES:
            return {"success": False, "error": "Unsupported grading language"}
        typed = function_name or function_contract is not None
        if typed:
            from app.services.function_grading import prepare_function_cases, build_function_source
            try:
                parameters, returns, test_cases = prepare_function_cases(
                    language.lower(), function_name, function_contract, test_cases)
            except (TypeError, ValueError):
                return {"success": False, "all_passed": False,
                        "error": "Unsupported or invalid typed function grading contract."}
        elif any(not isinstance(c.get("input"), str)
                 or not isinstance(c.get("expected", c.get("expected_output")), str)
                 or type(c.get("is_hidden", False)) is not bool for c in test_cases):
            return {"success": False, "all_passed": False, "error": "Invalid stdin/stdout grading contract"}
        # Older protected callers did not reliably mark hidden cases. Only
        # explicit public cases may be projected; unknown visibility is hidden.
        if protected:
            # At least one declared visible case and two explicitly private
            # cases are required for official grading. Unknown visibility is
            # redacted but cannot satisfy the private inventory requirement.
            if (sum(c.get("is_hidden") is False for c in test_cases)<1
                or sum(c.get("is_hidden") is True for c in test_cases)<2):
                return {"success": False, "all_passed": False,
                        "error": "Approved visible and hidden grading cases required."}
            test_cases = [{**c, "is_hidden": c.get("is_hidden") is not False} for c in test_cases]
        timeout = max(1, min(int(timeout or 5), self.MAX_TIMEOUT))
        # Hidden/protected suites may never be sent to Piston/public fallback
        # providers, nor the development-only local subprocess runner.
        private = bool(typed) or protected or any(c.get("is_hidden") is True for c in test_cases)
        config = get_settings()
        if execute_case is None and (private or config.DOCKER_SANDBOX_ENABLED):
            from app.services.docker_sandbox import get_docker_sandbox, LANGUAGE_CONFIGS
            from dataclasses import asdict
            if (not config.DOCKER_SANDBOX_ENABLED or not config.DOCKER_SANDBOX_NETWORK_DISABLED
                or not config.DOCKER_SANDBOX_READ_ONLY_ROOTFS or language.lower() not in LANGUAGE_CONFIGS):
                return {"success": False, "all_passed": False,
                        "error": "Private isolated grading unavailable; no score recorded."}
            sandbox = get_docker_sandbox()
            async def runner(code, lang, stdin, timeout):
                return asdict(await sandbox.execute(code, lang, stdin, timeout))
            tc_semaphore = asyncio.Semaphore(1)
        else:
            # execute_case is a server-only dependency injection for trusted tests.
            runner = execute_case or self.execute_code
            tc_semaphore = asyncio.Semaphore(6)

        async def run_single_test(idx, case):
            async with tc_semaphore:
                stdin = case["input"]
                try:
                    code = (build_function_source(source_code, language.lower(), function_name,
                                parameters, returns, case["args"]) if typed else source_code)
                    if len(code) > self.MAX_CODE_LENGTH:
                        return None
                    execution = await runner(code, language, "" if typed else stdin, timeout)
                    return case_projection(idx, case, execution, self._normalize_text)
                except Exception:
                    # No provider exception text, hidden input or partial score.
                    return None

        results = await asyncio.gather(*(run_single_test(idx, case) for idx, case in enumerate(test_cases)))
        return aggregate_cases(results, len(test_cases))

    async def generate_execution_trace(
        self, code: str, language: str, stdin: str = "",
    ) -> Dict[str, Any]:
        """Do not claim execution until an isolated tracer returns observed steps.

        This is also the queued worker's entry point. Never send submitted
        source or stdin to an external model or synthesize execution state.
        """
        return {
            "success": False,
            "source": "disabled",
            "language": (language or "").lower(),
            "steps": [],
            "error": TRACE_UNAVAILABLE_MESSAGE,
        }

    def get_boilerplate(self, language: str, problem_type: str = "general") -> str:
        """Get starter code boilerplate for a language."""
        lang_boilerplates = self.BOILERPLATES.get(language.lower(), {})
        return lang_boilerplates.get(problem_type, lang_boilerplates.get("general", "# Your code here"))

    def get_problem_boilerplate(self, language: str, problem_topics: List[str]) -> str:
        """Get boilerplate based on problem's topic categories."""
        lang = language.lower()
        topic_set = set(t.lower() for t in problem_topics)

        # Map problem topics to boilerplate types
        if any(t in topic_set for t in ["linked list", "linked_list", "linkedlist"]):
            return self.get_boilerplate(lang, "linked_list")
        elif any(t in topic_set for t in ["binary tree", "binary_tree", "tree", "bst"]):
            return self.get_boilerplate(lang, "binary_tree")
        elif any(t in topic_set for t in ["graph", "bfs", "dfs"]):
            return self.get_boilerplate(lang, "graph")
        elif any(t in topic_set for t in ["dynamic programming", "dp"]):
            return self.get_boilerplate(lang, "dp")
        else:
            return self.get_boilerplate(lang, "class")

    def get_supported_languages(self) -> List[Dict[str, str]]:
        """Get list of supported languages."""
        return [
            {"id": lang, "name": config["language"].title(), "version": config["version"]}
            for lang, config in self.SUPPORTED_LANGUAGES.items()
        ]

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is not None and not self._client.is_closed:
            return self._client

        if self._client_lock is None:
            self._client_lock = asyncio.Lock()

        async with self._client_lock:
            if self._client is None or self._client.is_closed:
                limits = httpx.Limits(
                    max_connections=20,
                    max_keepalive_connections=10,
                    keepalive_expiry=30.0,
                )
                timeout = httpx.Timeout(10.0, connect=5.0)
                try:
                    import h2  # noqa: F401

                    http2 = True
                except ImportError:
                    http2 = False
                self._client = httpx.AsyncClient(timeout=timeout, limits=limits, http2=http2)
        return self._client

    async def _get_semaphore(self) -> asyncio.Semaphore:
        if self._semaphore is None:
            self._semaphore = asyncio.Semaphore(12)
        return self._semaphore

    @staticmethod
    def _normalize_text(value) -> str:
        # Test-case inputs/expecteds are not always strings: several
        # verified banks store structured args (e.g. [[2,7,11,15], 9]).
        # Canonicalize containers to compact JSON (same rule as the batch
        # runner's _canon); strings keep exact legacy behavior.
        if value is None:
            value = ""
        if not isinstance(value, str):
            try:
                import json as _json

                def _j(x):
                    if isinstance(x, tuple):
                        return [_j(y) for y in x]
                    if isinstance(x, list):
                        return [_j(y) for y in x]
                    return x

                value = _json.dumps(_j(value), separators=(",", ":"))
            except Exception:
                value = str(value)
        return "\n".join(line.rstrip() for line in value.strip().splitlines())

    async def _grade_python_batched(
        self,
        source_code: str,
        test_cases: List[Dict[str, str]],
        function_name: str = "",
    ) -> Optional[Dict[str, Any]]:
        """Grade a Python submission against all test cases in ONE local
        sandbox process. Returns the standard result dict, or None if the
        local batch runner is unavailable (caller falls back to legacy path)."""
        # Never run untrusted learner code in the API worker by default.
        # A separately isolated compiler service is required for production.
        return None

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()

    async def _check_circuit_breaker(self) -> bool:
        return await compiler_breaker.allow_request()

    async def _record_success(self):
        await compiler_breaker.record_success()

    async def _record_failure(self):
        await compiler_breaker.record_failure()

    async def _try_gcp_compiler(self, language: str, code: str, stdin: str,
                                timeout: int) -> Dict[str, Any]:
        """Own compiler microservice (Cloud Run free tier) — first fallback hop.

        Thin HTTP client only: auth, timeout, and shape-check live here; all
        sandboxing lives in backend/compiler-service (never in this backend).
        Returns {} on any failure so the chain falls through to Piston.
        """
        settings = get_settings()
        base = (settings.COMPILER_SERVICE_URL or "").rstrip("/")
        if not base:
            return {}
        if (language or "").lower() not in ("python", "javascript"):
            return {}
        started = time.perf_counter()
        try:
            client = await self._get_client()
            response = await client.post(
                base + "/execute",
                json={"code": code, "language": (language or "").lower(),
                      "stdin": stdin or "", "timeout": max(1, min(int(timeout or 5), 15))},
                headers={"Authorization": f"Bearer {settings.COMPILER_SERVICE_KEY}"},
                timeout=min(int(timeout or 5) + 10, 30),
            )
            if response.status_code != 200:
                await request_metrics.record("compiler", "failure",
                                             error=f"Compiler service HTTP {response.status_code}")
                return {}
            data = response.json()
            if not isinstance(data, dict) or "success" not in data:
                return {}
            await request_metrics.record(
                "compiler", "success" if data.get("success") else "failure",
                duration_ms=(time.perf_counter() - started) * 1000)
            data.setdefault("source", "gcp_compiler")
            return data
        except Exception as e:
            await request_metrics.record("compiler", "failure", error=f"Compiler service: {e!r}"[:200])
            return {}

    async def _try_fallback(self, language: str, code: str, stdin: str, timeout: int) -> Dict[str, Any]:
        """Fallback chain when Piston is unavailable.

        Chain: own compiler service (Cloud Run) -> remote providers
        (Judge0/Wandbox/Glot.io, gated by USE_REMOTE_FALLBACKS) -> local
        sandbox (gated by USE_LOCAL_SANDBOX). Returns {} when every hop
        fails so the caller surfaces the original error.
        """
        try:
            own = await self._try_gcp_compiler(language, code, stdin, timeout)
            if own:
                return own
        except Exception:
            pass
        if get_settings().USE_REMOTE_FALLBACKS:
            try:
                remote = await execute_remote_fallback(language, code, stdin, timeout)
                if remote:
                    return remote
            except Exception:
                pass
        if not get_settings().USE_LOCAL_SANDBOX or get_settings().APP_ENVIRONMENT.lower() not in {"development", "test"}:
            return {}
        if (language or "").lower() not in LOCAL_LANGUAGES:
            return {}
        try:
            result = await execute_local(code, language, stdin, timeout)
            if result.get("source") == "local_sandbox":
                return result
        except Exception:
            return {}
        return {}


async def code_execution_engine_stub(user_id: str) -> dict:
    """Stub for CodeExecutionEngine."""
    return {"user_id": user_id}
