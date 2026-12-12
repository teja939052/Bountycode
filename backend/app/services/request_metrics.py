"""Bounded, process-local service telemetry (not persistent user analytics)."""
from threading import Lock
from math import isfinite


class RequestMetrics:
    SERVICES = frozenset({'ai', 'compiler', 'job_queue', 'http'})

    def __init__(self):
        self._lock = Lock()
        self._services = {}
        self._failures = 0
        self._last_error = None
        self._ai = {'calls': 0, 'tokens': 0, 'estimated_cost': 0.0}

    async def record(self, feature: str, status: str, **kwargs) -> None:
        service = feature if feature in self.SERVICES else 'other'
        with self._lock:
            row = self._services.setdefault(service, {'requests': 0, 'failures': 0, 'cache_hits': 0})
            row['requests'] += 1
            if status == 'failure':
                row['failures'] += 1
                self._failures += 1
                # Never retain raw provider errors, code, credentials or student data.
                self._last_error = service + ': failure'
            elif status == 'cache_hit':
                row['cache_hits'] += 1

    def record_ai_call(self, task, model, total_tokens, cost_estimate) -> None:
        # These are provider usage totals, separate from service request counts.
        with self._lock:
            self._ai['calls'] += 1
            if type(total_tokens) is int and total_tokens >= 0:
                self._ai['tokens'] += total_tokens
            if type(cost_estimate) in (int, float) and isfinite(cost_estimate) and cost_estimate >= 0:
                total = self._ai['estimated_cost'] + cost_estimate
                if isfinite(total):
                    self._ai['estimated_cost'] = total

    async def snapshot(self) -> dict:
        with self._lock:
            return {'scope': 'process', 'persistent': False,
                    'services': {key: dict(value) for key, value in self._services.items()},
                    'failures': self._failures, 'last_error': self._last_error,
                    'ai_usage': dict(self._ai)}

    async def __call__(self, user_id: str) -> dict:
        return await get_request_metrics(user_id)


metrics = request_metrics = RequestMetrics()


async def get_request_metrics(user_id: str) -> dict:
    # A process counter cannot truthfully be attributed to an individual user.
    return {'user_id': user_id, 'available': False, 'reason': 'per-user metrics not implemented'}


async def record_request_metric(user_id: str, endpoint: str, status_code: int, duration_ms: float) -> None:
    await request_metrics.record('http', 'failure' if status_code >= 400 else 'success')
