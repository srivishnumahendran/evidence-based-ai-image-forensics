"""Public-demo request guards: a per-client sliding-window rate limit and an in-flight cap.

Both are in-process (single uvicorn worker by design) and mutated only on the event loop.
"""

import time
from collections import deque

from fastapi import HTTPException

from server import config


class RateLimiter:
    def __init__(self, per_minute, max_clients=10_000):
        self.per_minute = per_minute
        self.max_clients = max_clients
        self._recent = {}

    def limited(self, client, now=None):
        if self.per_minute == 0:
            return False
        now = time.monotonic() if now is None else now
        if len(self._recent) > self.max_clients:  # bound memory: forget idle clients
            for key in [k for k, q in self._recent.items() if not q or now - q[-1] > 60]:
                del self._recent[key]
        window = self._recent.setdefault(client, deque())
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= self.per_minute:
            return True
        window.append(now)
        return False


class InFlightLimiter:
    def __init__(self, limit):
        self.limit = limit
        self.pending = 0

    def __enter__(self):
        if self.pending >= self.limit:
            raise HTTPException(
                status_code=429,
                detail="The server is busy analysing other images. Please retry in a few seconds.",
                headers={"Retry-After": "5"},
            )
        self.pending += 1
        return self

    def __exit__(self, *_exc):
        self.pending -= 1
        return False


rate_limiter = RateLimiter(config.RATE_LIMIT_PER_MINUTE)
in_flight = InFlightLimiter(config.MAX_PENDING_ANALYSES)


def check_rate_limit(client):
    if rate_limiter.limited(client):
        raise HTTPException(
            status_code=429,
            detail="Too many analyses from this address. Please wait a minute and try again.",
            headers={"Retry-After": "60"},
        )
