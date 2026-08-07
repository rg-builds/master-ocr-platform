"""API key authentication and rate limiting.

The rate limiter is a fixed-window counter held in process memory. That is the
right amount of machinery for the single-instance EC2 deployment this targets: no
Redis to run, no network hop on the hot path. It does mean limits are per-process,
so running multiple workers multiplies the effective ceiling, and a restart
forgets all counters. Both are acceptable here; a multi-instance deployment would
need a shared store.
"""
from __future__ import annotations

import logging
import secrets
import threading
import time

from fastapi import HTTPException, Request, status

from config import get_settings

logger = logging.getLogger("master-ocr.security")


class RateLimiter:
    """Fixed-window request counter, keyed by an arbitrary identity string."""

    def __init__(self, limit: int, window_seconds: int):
        self.limit = limit
        self.window = window_seconds
        self._hits: dict[str, tuple[int, float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> tuple[bool, int]:
        """Record a hit for ``key``.

        Returns ``(allowed, retry_after_seconds)``. ``retry_after_seconds`` is
        only meaningful when the request was denied.
        """
        now = time.monotonic()
        with self._lock:
            count, window_start = self._hits.get(key, (0, now))

            if now - window_start >= self.window:
                # Window elapsed, start a fresh one.
                self._hits[key] = (1, now)
                return True, 0

            if count >= self.limit:
                retry_after = max(1, int(self.window - (now - window_start)))
                return False, retry_after

            self._hits[key] = (count + 1, window_start)
            self._prune(now)
            return True, 0

    def _prune(self, now: float) -> None:
        """Drop expired windows so memory does not grow without bound.

        Called under the lock, and only when the table is large enough to be
        worth the scan.
        """
        if len(self._hits) < 1024:
            return
        expired = [k for k, (_, start) in self._hits.items() if now - start >= self.window]
        for k in expired:
            del self._hits[k]

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


def _build_limiters() -> tuple[RateLimiter, RateLimiter]:
    settings = get_settings()
    return (
        RateLimiter(settings.rate_limit_requests, settings.rate_limit_window_seconds),
        RateLimiter(settings.demo_rate_limit_requests, settings.demo_rate_limit_window_seconds),
    )


_api_limiter: RateLimiter | None = None
_demo_limiter: RateLimiter | None = None


def _limiters() -> tuple[RateLimiter, RateLimiter]:
    global _api_limiter, _demo_limiter
    if _api_limiter is None or _demo_limiter is None:
        _api_limiter, _demo_limiter = _build_limiters()
    return _api_limiter, _demo_limiter


def reset_limiters() -> None:
    """Rebuild limiters from current settings. Used by tests."""
    global _api_limiter, _demo_limiter
    _api_limiter = None
    _demo_limiter = None


def client_identity(request: Request) -> str:
    """Best-effort client identifier for demo rate limiting.

    Behind nginx the peer address is the proxy, so the forwarded header is
    consulted first. That header is client-controllable when the app is exposed
    directly, which is precisely why the demo also carries hard size and page
    caps rather than relying on rate limiting alone.
    """
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def require_api_key(request: Request) -> str:
    """FastAPI dependency enforcing API key auth, then the per-key rate limit.

    Returns a short, non-reversible key fingerprint suitable for logging.
    """
    settings = get_settings()
    supplied = request.headers.get(settings.api_key_header)

    if not supplied:
        # Never echo the header value, present or not.
        logger.warning("Rejected %s: missing API key", request.url.path)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Missing {settings.api_key_header} header.",
        )

    # Compare against every configured key in constant time, so response latency
    # does not leak how much of a guessed key was correct.
    matched = False
    for candidate in settings.api_keys:
        if secrets.compare_digest(supplied, candidate):
            matched = True

    if not matched:
        logger.warning("Rejected %s: invalid API key", request.url.path)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key.",
        )

    fingerprint = _fingerprint(supplied)
    api_limiter, _ = _limiters()
    allowed, retry_after = api_limiter.check(fingerprint)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded.",
            headers={"Retry-After": str(retry_after)},
        )

    return fingerprint


async def demo_rate_limit(request: Request) -> str:
    """FastAPI dependency applying the stricter public demo rate limit."""
    identity = client_identity(request)
    _, demo_limiter = _limiters()
    allowed, retry_after = demo_limiter.check(identity)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                "Demo rate limit reached. Try again shortly, or use the "
                "authenticated API for higher throughput."
            ),
            headers={"Retry-After": str(retry_after)},
        )
    return identity


def _fingerprint(key: str) -> str:
    """Stable, short, non-reversible identifier for an API key."""
    import hashlib

    return hashlib.sha256(key.encode()).hexdigest()[:12]
