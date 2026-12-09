"""Upload size limit while the body is received (design document 4.10 step 1).

FastAPI parses a multipart body completely before the endpoint runs, so the
5 MB file limit has to be enforced earlier, here. For upload paths:

* a Content-Length above the limit is refused at once with 413 FILE_TOO_LARGE;
* otherwise the body is counted while it streams in, and the request is cut
  off with 413 as soon as it passes the limit (chunked bodies too).

The limit is the file limit plus a small allowance for the multipart
boundaries and part headers; the endpoint checks the file itself exactly.
"""

import re

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import error_response

FILE_LIMIT_BYTES = 5 * 1024 * 1024
MULTIPART_ALLOWANCE = 64 * 1024
BODY_LIMIT_BYTES = FILE_LIMIT_BYTES + MULTIPART_ALLOWANCE

# (method, path) pairs that accept a file upload. POST /api/notes also takes
# JSON; a note body is far below this limit (BR-012: 20,000 characters).
UPLOAD_ROUTES = frozenset({("POST", "/api/profile/avatar"), ("POST", "/api/notes")})
_NOTE_IMAGES = re.compile(r"^/api/notes/[0-9A-Fa-f-]{36}/images$")


def is_upload(method: str, path: str) -> bool:
    return (method, path) in UPLOAD_ROUTES or (method == "POST" and bool(_NOTE_IMAGES.match(path)))


class _TooLarge(BaseException):  # noqa: N818
    # BaseException on purpose: FastAPI turns any Exception raised while it
    # parses a body into a generic 400, and this must reach the middleware.
    pass


class BodyLimitMiddleware:
    def __init__(self, app: ASGIApp, limit: int = BODY_LIMIT_BYTES) -> None:
        self.app = app
        self.limit = limit

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not is_upload(scope["method"], scope["path"]):
            await self.app(scope, receive, send)
            return

        length = Headers(scope=scope).get("content-length")
        if length is not None and length.strip().isdigit() and int(length) > self.limit:
            await error_response(413, "FILE_TOO_LARGE")(scope, receive, send)
            return

        received = 0
        started = False

        async def counting_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.limit:
                    raise _TooLarge
            return message

        async def tracking_send(message: Message) -> None:
            nonlocal started
            if message["type"] == "http.response.start":
                started = True
            await send(message)

        try:
            await self.app(scope, counting_receive, tracking_send)
        except _TooLarge:
            if not started:
                await error_response(413, "FILE_TOO_LARGE")(scope, receive, send)
