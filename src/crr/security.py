"""MD008-F — smallest-necessary security hardening (additive, no breaking changes).

- Credential lifecycle: optional ``api_keys.expires_at`` (additive migration), key
  management endpoints (create/list/revoke/rotate; raw secret returned exactly once,
  never stored or listed), and fail-closed expiry checks on every auth path.
- Request limits: global JSON body-size cap (413, safe envelope) and assessment
  scan/evaluation limits (already in assessment-0.1).
- Safe errors: catch-all 500 handler returns the standard error envelope with no
  internals; validation errors stay generic; no tracebacks leave the process.
- Process-local rate limiting: fixed-window counters in memory, per bearer-token-hash
  (or client IP when unauthenticated), plus a stricter limit on the workspace login.
  Limitation (documented): counters are per process, reset on restart, and are not
  shared across replicas — adequate for a single-process reference deployment, not a
  distributed control.
"""

from __future__ import annotations

import hashlib
import logging
import os
import secrets
import threading
import time
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from crr.models import Actor, APIKey

logger = logging.getLogger("crr.security")

router = APIRouter()

DEFAULT_RATE_LIMIT_PER_MINUTE = 120
DEFAULT_LOGIN_RATE_LIMIT_PER_MINUTE = 10
DEFAULT_MAX_BODY_BYTES = 256 * 1024


def _api():
    from crr import api

    return api


def _fail(request: Request, status: int, code: str, category: str, message: str):
    _api()._fail(request, status, code, category, message)


def _envelope(request: Request, data: Any):
    return _api()._envelope(request, data)


def _session_dependency():
    return _api().db_session


def _scope_dependency(scope: str):
    return _api().scope_required(scope)


def key_is_usable(key: APIKey, now: datetime | None = None) -> bool:
    """Fail-closed credential check: not revoked and not expired."""
    if key.revoked:
        return False
    if key.expires_at is not None:
        moment = now or datetime.now(UTC)
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=UTC)
        if key.expires_at <= moment:
            return False
    return True


class ProcessLocalRateLimiter:
    """Fixed-window, in-memory, per-process rate limiter (see module docstring)."""

    def __init__(self, per_minute: int):
        self.per_minute = max(0, per_minute)
        self._windows: dict[str, tuple[int, int]] = {}
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        if self.per_minute == 0:
            return True  # 0 disables limiting (explicit configuration)
        minute = int(time.time() // 60)
        with self._lock:
            window, count = self._windows.get(key, (minute, 0))
            if window != minute:
                window, count = minute, 0
            if count >= self.per_minute:
                self._windows[key] = (window, count)
                return False
            self._windows[key] = (window, count + 1)
            if len(self._windows) > 10_000:  # bound memory
                self._windows = {k: v for k, v in self._windows.items() if v[0] == minute}
            return True


def _error_response(
    request: Request, status: int, code: str, category: str, message: str, retryable: bool
):
    """Build a safe error envelope directly (middleware-raised exceptions bypass app handlers)."""
    from fastapi.responses import JSONResponse

    request_id = getattr(request.state, "request_id", f"req_{uuid4().hex}")
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code,
                "category": category,
                "severity": "BLOCKING",
                "message": message,
                "details": [],
                "retryable": retryable,
                "request_id": request_id,
                "correlation_id": request_id,
            }
        },
    )


def rate_limit_key(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        token = auth.split(" ", 1)[1].strip()
        if token:
            return "key:" + hashlib.sha256(token.encode("utf-8")).hexdigest()[:32]
    client = request.client.host if request.client else "unknown"
    return "ip:" + client


def configure_security(app) -> None:
    """Attach the body-size cap, rate limiter and safe 500 handler to the app."""
    max_body = int(os.getenv("CRR_MAX_BODY_BYTES", str(DEFAULT_MAX_BODY_BYTES)))
    rate_limit = int(os.getenv("CRR_RATE_LIMIT_PER_MINUTE", str(DEFAULT_RATE_LIMIT_PER_MINUTE)))
    login_rate_limit = int(
        os.getenv("CRR_LOGIN_RATE_LIMIT_PER_MINUTE", str(DEFAULT_LOGIN_RATE_LIMIT_PER_MINUTE))
    )
    app.state.max_body_bytes = max_body
    app.state.rate_limiter = ProcessLocalRateLimiter(rate_limit)
    app.state.login_rate_limiter = ProcessLocalRateLimiter(login_rate_limit)

    @app.middleware("http")
    async def security_limits(request: Request, call_next):
        # This middleware may run before request_context sets the id; keep _fail safe.
        if not hasattr(request.state, "request_id"):
            request.state.request_id = f"req_{uuid4().hex}"
        limit = request.app.state.max_body_bytes
        raw_length = request.headers.get("content-length")
        if raw_length is not None:
            try:
                if int(raw_length) > limit:
                    return _error_response(
                        request,
                        413,
                        "PAYLOAD_TOO_LARGE",
                        "REQUEST_LIMIT",
                        f"Request body exceeds the {limit}-byte limit.",
                        retryable=False,
                    )
            except ValueError:
                return _error_response(
                    request, 400, "BAD_REQUEST", "REQUEST", "Invalid Content-Length header.", False
                )
        # CP42 (MD014): the Content-Length check alone is bypassable with a
        # chunked request (no Content-Length). Bound ACTUAL body consumption:
        # for body-bearing methods, read the stream with a hard byte cap and
        # replay the buffered body downstream. This is a real bound regardless
        # of framing; oversized or endless streams are rejected with 413.
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            body = bytearray()
            more = True
            receive = request._receive
            while more:
                message = await receive()
                if message["type"] != "http.request":
                    break
                chunk = message.get("body", b"")
                body.extend(chunk)
                if len(body) > limit:
                    return _error_response(
                        request,
                        413,
                        "PAYLOAD_TOO_LARGE",
                        "REQUEST_LIMIT",
                        f"Request body exceeds the {limit}-byte limit (measured on the stream).",
                        retryable=False,
                    )
                more = message.get("more_body", False)
            replayed = False

            async def replay_receive():
                nonlocal replayed
                if not replayed:
                    replayed = True
                    return {
                        "type": "http.request",
                        "body": bytes(body),
                        "more_body": False,
                    }
                return {"type": "http.disconnect"}

            request._receive = replay_receive
        # CP41 (MD014): SameSite=Lax alone is not a universal CSRF solution. For
        # state-changing browser workflows, reject cross-origin requests when an
        # Origin header is present and does not match the request host.
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.url.path.startswith(
            "/workspace/"
        ):
            origin = request.headers.get("origin")
            if origin:
                from urllib.parse import urlparse

                origin_host = urlparse(origin).netloc
                if origin_host and origin_host != request.headers.get("host"):
                    return _error_response(
                        request,
                        403,
                        "CSRF_BLOCKED",
                        "CSRF",
                        "Cross-origin state-changing request rejected.",
                        retryable=False,
                    )
        path = request.url.path
        if path in {
            "/workspace/login",
            "/login",
            "/signup",
            "/auth/verify",
            "/auth/factor",
            "/auth/google",
            "/auth/callback",
        } and (request.method == "POST" or path == "/auth/callback"):
            limiter = request.app.state.login_rate_limiter
        elif path.startswith(("/v1/", "/workspace/")):
            limiter = request.app.state.rate_limiter
        else:
            limiter = None
        if limiter is not None and not limiter.allow(rate_limit_key(request)):
            return _error_response(
                request,
                429,
                "RATE_LIMITED",
                "RATE_LIMIT",
                "Rate limit exceeded. Retry later.",
                retryable=True,
            )
        return await call_next(request)

    @app.exception_handler(Exception)
    async def unhandled_errors(request: Request, exc: Exception):
        logger.exception("unhandled error", extra={"crr_path": request.url.path})
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "category": "SYSTEM",
                    "severity": "BLOCKING",
                    "message": "An internal error occurred. No internal details are disclosed.",
                    "details": [],
                    "retryable": True,
                    "request_id": request.state.request_id,
                    "correlation_id": request.state.request_id,
                }
            },
        )


# --- API key lifecycle endpoints --------------------------------------------------


class APIKeyCreate(BaseModel):
    actor_id: str = Field(min_length=1, max_length=80)
    scopes: list[str] = Field(min_length=1, max_length=20)
    expires_in_days: int | None = Field(default=None, ge=1, le=3650)


class APIKeyRotate(BaseModel):
    expires_in_days: int | None = Field(default=None, ge=1, le=3650)


def _key_metadata(key: APIKey) -> dict[str, Any]:
    return {
        "id": key.id,
        "organization_id": key.organization_id,
        "actor_id": key.actor_id,
        "scopes": list(key.scopes),
        "revoked": key.revoked,
        "created_at": key.created_at.isoformat(),
        "expires_at": key.expires_at.isoformat() if key.expires_at is not None else None,
    }


@router.get("/v1/api-keys")
def list_keys(
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("keys:read"))],
):
    """List key metadata for the caller's tenant. Secrets are never returned."""
    rows = session.scalars(
        select(APIKey)
        .where(APIKey.organization_id == principal.organization_id)
        .order_by(APIKey.created_at)
    ).all()
    return _envelope(request, [_key_metadata(key) for key in rows])


@router.post("/v1/api-keys", status_code=201)
def create_key(
    body: APIKeyCreate,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("keys:write"))],
):
    """Create a key for an actor of the caller's tenant. The raw secret is returned once."""
    actor = session.scalar(
        select(Actor).where(
            Actor.id == body.actor_id,
            Actor.organization_id == principal.organization_id,
            Actor.active.is_(True),
        )
    )
    if actor is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "Actor not found in your organization.")
    # Privilege-escalation guard: a caller may never mint a key with scopes it
    # does not itself hold (unless it is an admin). This prevents a developer
    # credential from obtaining worker/admin authority through key creation.
    caller_scopes = set(principal.scopes)
    if "admin:*" not in caller_scopes:
        excess = set(body.scopes) - caller_scopes
        if excess:
            _fail(
                request,
                403,
                "SCOPE_ESCALATION",
                "AUTHORIZATION",
                f"Cannot grant scopes beyond your own: {sorted(excess)}.",
            )
    secret = "crr_" + secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    expires_at = now + timedelta(days=body.expires_in_days) if body.expires_in_days else None
    key = APIKey(
        id="key_" + secrets.token_hex(12),
        organization_id=principal.organization_id,
        actor_id=body.actor_id,
        secret_hash=hashlib.sha256(secret.encode("utf-8")).hexdigest(),
        scopes=body.scopes,
        revoked=False,
        created_at=now,
        expires_at=expires_at,
    )
    session.add(key)
    session.commit()
    data = _key_metadata(key)
    data["secret"] = secret  # returned exactly once; only the hash is stored
    return _envelope(request, data)


def _get_own_key(request: Request, session: Session, principal, key_id: str) -> APIKey:
    key = session.scalar(
        select(APIKey).where(
            APIKey.id == key_id,
            APIKey.organization_id == principal.organization_id,
        )
    )
    if key is None:
        _fail(request, 404, "NOT_FOUND", "NOT_FOUND", "API key not found.")
    return key


@router.post("/v1/api-keys/{key_id}/revoke")
def revoke_key(
    key_id: str,
    request: Request,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("keys:write"))],
):
    key = _get_own_key(request, session, principal, key_id)
    key.revoked = True
    session.commit()
    return _envelope(request, _key_metadata(key))


@router.post("/v1/api-keys/{key_id}/rotate")
def rotate_key(
    key_id: str,
    request: Request,
    body: APIKeyRotate,
    session: Annotated[Session, Depends(_session_dependency())],
    principal: Annotated[Any, Depends(_scope_dependency("keys:write"))],
):
    """Rotate: revoke the old key and issue a new one with the same actor/scopes."""
    old = _get_own_key(request, session, principal, key_id)
    secret = "crr_" + secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    expires_at = now + timedelta(days=body.expires_in_days) if body.expires_in_days else None
    new_key = APIKey(
        id="key_" + secrets.token_hex(12),
        organization_id=old.organization_id,
        actor_id=old.actor_id,
        secret_hash=hashlib.sha256(secret.encode("utf-8")).hexdigest(),
        scopes=list(old.scopes),
        revoked=False,
        created_at=now,
        expires_at=expires_at,
    )
    old.revoked = True
    session.add(new_key)
    session.commit()
    data = _key_metadata(new_key)
    data["secret"] = secret  # new raw secret, returned once
    data["rotated_from"] = old.id
    return _envelope(request, data)
