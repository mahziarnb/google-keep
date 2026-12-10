"""In-memory rate limiting for sensitive endpoints (NFR-011, ADR-007).

Counters live in this process only: the deployment runs exactly one api
container with one Uvicorn worker, and counters reset when it restarts
(accepted MVP limit, ADR-007). Limits come from RATE_LIMIT_* variables in
`.env` (design document 3.3).

Each scope (login, register, otp, recovery) has up to three buckets: by
client IP, by IP plus contact, and by contact alone. Contacts are never kept
in memory as plain text: the bucket key is
HMAC-SHA256(SERVER_RATELIMIT_SECRET, normalized_contact).

Usage from an endpoint (wired in P3-T10):

    limiter: RateLimiter = Depends(get_rate_limiter)
    limiter.hit("login", ip=client_ip(request), contact=limit_contact(raw))

`hit` raises AppError 429 RATE_LIMITED with a Retry-After header (seconds)
when any bucket of the scope is full. A rejected attempt is not counted.
"""

from __future__ import annotations

import hashlib
import hmac
import math
import re
import threading
import time
from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from fastapi import Request

from app.core.errors import AppError
from app.domain.validation import normalize_contact

SCOPES = ("login", "register", "otp", "recovery")
BUCKET_KINDS = ("ip", "ip_contact", "contact")

# Environment variable -> (scope, bucket kind) and its MVP default (design
# document 3.3). Scopes without an entry for a kind have no such bucket.
DEFAULT_LIMITS: dict[str, str] = {
    "RATE_LIMIT_LOGIN_IP": "20/15m",
    "RATE_LIMIT_LOGIN_IP_CONTACT": "5/15m",
    "RATE_LIMIT_LOGIN_CONTACT": "20/15m",
    "RATE_LIMIT_REGISTER_IP": "10/1h",
    "RATE_LIMIT_REGISTER_CONTACT": "5/1h",
    "RATE_LIMIT_OTP_IP": "15/15m",
    "RATE_LIMIT_OTP_CONTACT": "5/15m",
    "RATE_LIMIT_RECOVERY_IP": "10/15m",
    "RATE_LIMIT_RECOVERY_CONTACT": "5/15m",
}

_RATE_RE = re.compile(r"^\s*(\d+)\s*/\s*(\d+)\s*([smh])\s*$")
_UNIT_SECONDS = {"s": 1, "m": 60, "h": 3600}

# How often (in seconds of clock time) stale buckets are swept from memory.
SWEEP_INTERVAL_SECONDS = 60.0


class RateLimitConfigError(ValueError):
    """Raised when a RATE_LIMIT_* value cannot be parsed."""


@dataclass(frozen=True)
class Rate:
    limit: int
    window_seconds: int


def parse_rate(name: str, value: str) -> Rate:
    """Parse "<count>/<number><s|m|h>", e.g. "5/15m". The error names the variable."""
    match = _RATE_RE.match(value)
    if not match:
        raise RateLimitConfigError(f"{name} must look like 5/15m (count/period with s, m or h)")
    limit = int(match.group(1))
    window = int(match.group(2)) * _UNIT_SECONDS[match.group(3)]
    if limit < 1 or window < 1:
        raise RateLimitConfigError(f"{name} must have a count and a period of at least 1")
    return Rate(limit=limit, window_seconds=window)


def _key_for(scope: str, kind: str) -> str:
    return f"RATE_LIMIT_{scope.upper()}_{kind.upper()}"


@dataclass(frozen=True)
class RateLimitConfig:
    """Parsed limits, keyed by (scope, bucket kind)."""

    rates: Mapping[tuple[str, str], Rate]

    @classmethod
    def from_env(cls, env: Mapping[str, str]) -> RateLimitConfig:
        rates: dict[tuple[str, str], Rate] = {}
        for scope in SCOPES:
            for kind in BUCKET_KINDS:
                name = _key_for(scope, kind)
                if name not in DEFAULT_LIMITS:
                    continue
                raw = env.get(name, "").strip() or DEFAULT_LIMITS[name]
                rates[(scope, kind)] = parse_rate(name, raw)
        return cls(rates=rates)

    @classmethod
    def defaults(cls) -> RateLimitConfig:
        return cls.from_env({})


def hash_contact(secret: str, normalized_contact: str) -> str:
    """HMAC-SHA256 of the contact; the caller normalizes it first."""
    return hmac.new(
        secret.encode("utf-8"), normalized_contact.encode("utf-8"), hashlib.sha256
    ).hexdigest()


class RateLimiter:
    """Sliding-window counters per bucket, held in this process only.

    Safe for asyncio (no await inside) and for sync endpoints run in a thread
    pool (a lock guards the counters). Memory stays bounded: buckets with no
    attempt inside their window are swept regularly.
    """

    def __init__(
        self,
        config: RateLimitConfig,
        secret: str,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._config = config
        self._secret = secret
        self._clock = clock
        self._lock = threading.Lock()
        # bucket key -> timestamps of counted attempts, oldest first
        self._hits: dict[tuple[str, str, str], deque[float]] = {}
        self._windows: dict[tuple[str, str, str], int] = {}
        self._last_sweep = clock()

    @property
    def bucket_count(self) -> int:
        return len(self._hits)

    def hit(self, scope: str, *, ip: str | None = None, contact: str | None = None) -> None:
        """Count one attempt, or raise 429 if any bucket of the scope is full."""
        if scope not in SCOPES:
            raise ValueError(f"unknown rate-limit scope {scope!r}")
        contact_key = hash_contact(self._secret, contact) if contact is not None else None

        candidates: list[tuple[tuple[str, str, str], Rate]] = []
        for kind in BUCKET_KINDS:
            rate = self._config.rates.get((scope, kind))
            if rate is None:
                continue
            if kind == "ip" and ip is not None:
                ident = ip
            elif kind == "ip_contact" and ip is not None and contact_key is not None:
                ident = f"{ip}|{contact_key}"
            elif kind == "contact" and contact_key is not None:
                ident = contact_key
            else:
                continue
            candidates.append(((scope, kind, ident), rate))

        with self._lock:
            now = self._clock()
            self._maybe_sweep(now)

            retry_after = 0
            for key, rate in candidates:
                hits = self._hits.get(key)
                if hits is None:
                    continue
                self._drop_old(hits, now, rate.window_seconds)
                if len(hits) >= rate.limit:
                    # (hits[0] - now) first: a large monotonic clock value plus the
                    # window, minus now, can round up past the window and add a second.
                    wait = (hits[0] - now) + rate.window_seconds
                    retry_after = max(retry_after, max(1, math.ceil(wait)))
            if retry_after:
                raise AppError(
                    429,
                    "RATE_LIMITED",
                    detail={"retry_after": retry_after},
                    headers={"Retry-After": str(retry_after)},
                )

            for key, rate in candidates:
                self._hits.setdefault(key, deque()).append(now)
                self._windows[key] = rate.window_seconds

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()
            self._windows.clear()

    @staticmethod
    def _drop_old(hits: deque[float], now: float, window: int) -> None:
        while hits and hits[0] <= now - window:
            hits.popleft()

    def _maybe_sweep(self, now: float) -> None:
        if now - self._last_sweep < SWEEP_INTERVAL_SECONDS:
            return
        self._last_sweep = now
        for key in list(self._hits):
            hits = self._hits[key]
            self._drop_old(hits, now, self._windows[key])
            if not hits:
                del self._hits[key]
                del self._windows[key]


def client_ip(request: Request) -> str:
    """The client's IP. Uvicorn already replaced it with the real address from
    X-Forwarded-For, trusting only the proxy's fixed IP (ADR-003, ADR-007)."""
    return request.client.host if request.client else "unknown"


def get_rate_limiter(request: Request) -> RateLimiter:
    limiter: RateLimiter = request.app.state.rate_limiter
    return limiter


def limit_contact(raw_contact: str | None) -> str | None:
    """The normalized contact for a contact bucket, or None if it is malformed.

    A malformed contact is still counted in the IP bucket; the endpoint then
    answers 422 as usual.
    """
    if raw_contact is None:
        return None
    try:
        contact_type, value = normalize_contact(raw_contact)
    except AppError:
        return None
    return f"{contact_type}:{value}"


def user_password_key(user_id: object) -> str:
    """Bucket key for checks of a signed-in user's current password (P8-T02, A-45).

    Changing the password, adding or changing a contact and removing one all
    check the current password. They count against the "login" scope, keyed
    by the user, so a stolen session cannot be used to guess the password
    faster than the login page allows (NFR-011).
    """
    return f"user:{user_id}"
