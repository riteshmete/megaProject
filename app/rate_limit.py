"""Limits how often one user (one IP address) can call the API, so nobody can use up our Groq quota.

The counts are kept in memory. That's fine for one server process (how Render runs this app),
and they reset when the server restarts.
"""

import threading
import time

from fastapi import Request


class TooManyRequestsError(Exception):
    """Raised when a user went over the limit. The message is shown to the user."""


class RateLimit:
    def __init__(self, max_requests: int, per_seconds: int):
        self.max_requests = max_requests
        self.per_seconds = per_seconds
        self.requests: dict[str, list[float]] = {}   # IP address -> times of its recent requests
        self.lock = threading.Lock()                 # requests run on several threads at once

    def __call__(self, request: Request) -> None:
        """FastAPI calls this before the endpoint (see "dependencies" in routes.py)."""
        ip = request.client.host if request.client else "unknown"
        now = time.time()

        with self.lock:
            # Forget all requests that are older than the time window
            for known_ip in list(self.requests):
                recent = [t for t in self.requests[known_ip] if now - t < self.per_seconds]
                if recent:
                    self.requests[known_ip] = recent
                else:
                    del self.requests[known_ip]

            times = self.requests.setdefault(ip, [])
            if len(times) >= self.max_requests:
                minutes = self.per_seconds // 60
                raise TooManyRequestsError(
                    f"You can do this {self.max_requests} times per {minutes} minutes. Please try again later."
                )
            times.append(now)

    def reset(self) -> None:
        """Forget everything (used by the tests)."""
        with self.lock:
            self.requests.clear()


# Explaining a document is the expensive call; questions are smaller
analyze_limit = RateLimit(max_requests=10, per_seconds=60 * 60)
ask_limit = RateLimit(max_requests=60, per_seconds=60 * 60)
