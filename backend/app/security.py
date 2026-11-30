"""Small, dependency-free API hardening middleware."""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.errors import BODY_TOO_LARGE, INVALID_JSON, http_detail


class ApiHardeningMiddleware(BaseHTTPMiddleware):
    """Bound API request bodies before parsing and apply defensive headers."""

    def __init__(self, app, max_body_bytes: int = 16_384):
        super().__init__(app)
        self.max_body_bytes = max_body_bytes

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path.startswith("/api/"):
            content_length = request.headers.get("content-length")
            if content_length:
                try:
                    declared_length = int(content_length)
                except ValueError:
                    user_error = INVALID_JSON
                    return JSONResponse(
                        status_code=user_error.status_code,
                        content={"detail": http_detail(user_error)},
                    )
                if declared_length < 0 or declared_length > self.max_body_bytes:
                    user_error = BODY_TOO_LARGE
                    return JSONResponse(
                        status_code=user_error.status_code,
                        content={"detail": http_detail(user_error)},
                    )

            # Stream into a bounded buffer. Do not call request.body() here:
            # that would read an unbounded chunked body before checking its size.
            chunks: list[bytes] = []
            received = 0
            async for chunk in request.stream():
                received += len(chunk)
                if received > self.max_body_bytes:
                    user_error = BODY_TOO_LARGE
                    return JSONResponse(
                        status_code=user_error.status_code,
                        content={"detail": http_detail(user_error)},
                    )
                chunks.append(chunk)
            request._body = b"".join(chunks)

        response = await call_next(request)
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["X-Content-Type-Options"] = "nosniff"
            response.headers["X-Frame-Options"] = "DENY"
            response.headers["Referrer-Policy"] = "no-referrer"
            response.headers["Permissions-Policy"] = (
                "camera=(), microphone=(), geolocation=()"
            )
        return response
