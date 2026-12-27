import asyncio
import time
from collections import defaultdict, deque
from typing import Deque, Dict, Tuple


class SlidingWindowRateLimiter:
    """Asyncio-safe in-memory sliding window rate limiter keyed by user/action."""

    def __init__(self, max_requests: int = 5, window_seconds: float = 10.0) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._events: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = asyncio.Lock()

    async def check_and_record(self, key: str) -> Tuple[bool, float]:
        """Return (allowed, retry_after_seconds)."""
        async with self._lock:
            now = time.monotonic()
            cutoff = now - self.window_seconds
            bucket = self._events[key]

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= self.max_requests:
                retry_after = max(0.1, self.window_seconds - (now - bucket[0]))
                return False, round(retry_after, 2)

            bucket.append(now)
            return True, 0.0

    async def reset(self, key: str | None = None) -> None:
        async with self._lock:
            if key is None:
                self._events.clear()
            else:
                self._events.pop(key, None)

