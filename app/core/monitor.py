import time
from collections import defaultdict
from threading import Lock
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.logging import get_logger

logger = get_logger("monitor")


class Metrics:
    def __init__(self):
        self._lock = Lock()
        self._reset_time = time.time()
        self.total_requests = 0
        self.total_errors = 0
        self.total_response_time = 0.0
        self.path_stats = defaultdict(lambda: {"count": 0, "errors": 0, "total_time": 0.0})
        self.status_stats = defaultdict(int)

    def record(self, path: str, method: str, status_code: int, elapsed: float):
        with self._lock:
            self.total_requests += 1
            self.total_response_time += elapsed

            key = f"{method} {path}"
            self.path_stats[key]["count"] += 1
            self.path_stats[key]["total_time"] += elapsed
            if status_code >= 400:
                self.path_stats[key]["errors"] += 1
                self.total_errors += 1

            self.status_stats[status_code] += 1

    def get_stats(self) -> dict:
        with self._lock:
            uptime = time.time() - self._reset_time
            avg_response = self.total_response_time / self.total_requests if self.total_requests else 0
            error_rate = self.total_errors / self.total_requests * 100 if self.total_requests else 0

            top_slow = sorted(
                self.path_stats.items(),
                key=lambda x: x[1]["total_time"] / x[1]["count"],
                reverse=True,
            )[:10]

            top_errors = sorted(
                [(k, v) for k, v in self.path_stats.items() if v["errors"] > 0],
                key=lambda x: x[1]["errors"],
                reverse=True,
            )[:10]

            return {
                "uptime_seconds": round(uptime, 1),
                "total_requests": self.total_requests,
                "total_errors": self.total_errors,
                "error_rate_percent": round(error_rate, 2),
                "avg_response_ms": round(avg_response, 2),
                "status_distribution": dict(self.status_stats),
                "slowest_endpoints": [
                    {
                        "path": k,
                        "count": v["count"],
                        "avg_ms": round(v["total_time"] / v["count"], 2),
                    }
                    for k, v in top_slow
                ],
                "error_endpoints": [
                    {
                        "path": k,
                        "errors": v["errors"],
                        "count": v["count"],
                    }
                    for k, v in top_errors
                ],
            }

    def reset(self):
        with self._lock:
            self._reset_time = time.time()
            self.total_requests = 0
            self.total_errors = 0
            self.total_response_time = 0.0
            self.path_stats = defaultdict(lambda: {"count": 0, "errors": 0, "total_time": 0.0})
            self.status_stats = defaultdict(int)


metrics = Metrics()


class PerformanceMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        elapsed = (time.time() - start) * 1000

        path = str(request.url.path)
        method = request.method
        status_code = response.status_code

        metrics.record(path, method, status_code, elapsed)

        if elapsed > 3000:
            logger.warning(
                "SLOW REQUEST: %s %s took %.1fms (status=%d)",
                method,
                path,
                elapsed,
                status_code,
                extra={
                    "request_id": getattr(request.state, "request_id", "-"),
                    "user_id": "-",
                },
            )

        return response
