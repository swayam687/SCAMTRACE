"""Lightweight thread-safe in-memory IP sliding-window rate limiter."""

from __future__ import annotations

import math
import threading
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request


def extract_client_ip(request: Request) -> str:
    """Resolve client IP from X-Forwarded-For (first hop) or socket peer."""
    forwarded = request.headers.get("x-forwarded-for", "").strip()
    if forwarded:
        first_hop = forwarded.split(",")[0].strip()
        if first_hop:
            return first_hop
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


class InMemoryRateLimiter:
    """Fixed/sliding window per-IP rate limiter for API abuse protection."""

    def __init__(self, max_requests: int = 20, window_seconds: int = 60) -> None:
        self.max_requests = max(1, max_requests)
        self.window_seconds = max(1, window_seconds)
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, now: float | None = None) -> tuple[bool, int]:
        """Record a hit for key and return (allowed, retry_after_seconds)."""
        ts = time.monotonic() if now is None else now
        cutoff = ts - self.window_seconds

        with self._lock:
            bucket = self._hits[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(1, math.ceil(self.window_seconds - (ts - bucket[0])))
                return False, retry_after

            bucket.append(ts)
            if len(self._hits) > 10000:
                stale_keys = [k for k, q in self._hits.items() if not q or q[-1] <= cutoff]
                for k in stale_keys:
                    del self._hits[k]
            return True, 0

    def enforce(self, request: Request) -> None:
        """Raise HTTP 429 if the caller IP exceeds the configured rate limit."""
        client_ip = extract_client_ip(request)
        allowed, retry_after = self.check(client_ip)
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail=(
                    f"Rate limit exceeded ({self.max_requests} requests per "
                    f"{self.window_seconds}s). Please wait {retry_after}s and try again."
                ),
                headers={"Retry-After": str(retry_after)},
            )

    def reset(self) -> None:
        """Clear all tracked rate-limit buckets (for isolated test suites)."""
        with self._lock:
            self._hits.clear()
