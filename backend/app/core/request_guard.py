"""CSRF protection for state-changing requests (design document 3.2).

Every POST, PUT, PATCH and DELETE request must:
1. carry an Origin header equal to APP_ORIGIN, otherwise 403 ORIGIN_MISMATCH;
2. send its body as application/json or (for uploads) multipart/form-data,
   otherwise 415 UNSUPPORTED_MEDIA_TYPE.

GET, HEAD and OPTIONS are not checked. A request with no body at all (for
example a DELETE) has no content type to check and passes the second rule.
Together with SameSite=Strict cookies this replaces a separate CSRF token.
"""

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.errors import error_response

STATE_CHANGING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
ALLOWED_CONTENT_TYPES = frozenset({"application/json", "multipart/form-data"})


def _has_body(headers: Headers) -> bool:
    if "transfer-encoding" in headers:
        return True
    length = headers.get("content-length")
    return length is not None and length.strip() not in ("", "0")


def _media_type(content_type: str) -> str:
    # "application/json; charset=utf-8" -> "application/json"
    return content_type.split(";", 1)[0].strip().lower()


class RequestGuardMiddleware:
    """Pure ASGI middleware, so it runs before any route or body parsing."""

    def __init__(self, app: ASGIApp, app_origin: str) -> None:
        self.app = app
        self.app_origin = app_origin.rstrip("/")

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in STATE_CHANGING_METHODS:
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)

        if headers.get("origin", "").rstrip("/") != self.app_origin:
            await error_response(403, "ORIGIN_MISMATCH")(scope, receive, send)
            return

        content_type = headers.get("content-type")
        if content_type is not None or _has_body(headers):
            if _media_type(content_type or "") not in ALLOWED_CONTENT_TYPES:
                await error_response(415, "UNSUPPORTED_MEDIA_TYPE")(scope, receive, send)
                return

        await self.app(scope, receive, send)
