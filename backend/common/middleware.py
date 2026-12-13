"""Correlation ID middleware (SPEC §7.1, §14).

Must be the first entry in MIDDLEWARE so that every later layer, and every log line, sees the ID.
"""

import re
import time
import uuid
from collections.abc import Awaitable, Callable
from inspect import iscoroutinefunction

import structlog
from django.http import HttpRequest, HttpResponse
from django.utils.decorators import sync_and_async_middleware

REQUEST_ID_HEADER = "X-Request-ID"
# Accept a client-supplied ID only if it is short and boring. Anything else could carry log
# injection (newlines, JSON) or bloat every log line.
_VALID_REQUEST_ID = re.compile(r"[A-Za-z0-9_-]{8,64}")

log = structlog.get_logger(__name__)


def _correlation_id_for(request: HttpRequest) -> str:
    supplied = request.headers.get(REQUEST_ID_HEADER, "")
    if _VALID_REQUEST_ID.fullmatch(supplied):
        return supplied
    return uuid.uuid4().hex


def _start(request: HttpRequest) -> tuple[str, float]:
    correlation_id = _correlation_id_for(request)
    # A contextvar is per-request state that is safe under ASGI concurrency; clearing first
    # guarantees nothing leaks from a previous request handled by the same worker.
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(correlation_id=correlation_id)
    return correlation_id, time.perf_counter()


def _finish(
    request: HttpRequest, response: HttpResponse, correlation_id: str, started: float
) -> HttpResponse:
    response[REQUEST_ID_HEADER] = correlation_id
    match = request.resolver_match
    log.info(
        "request_finished",
        method=request.method,
        # The route template (not the raw URL) keeps IDs and query strings out of the logs.
        route=match.route if match else None,
        status=response.status_code,
        latency_ms=round((time.perf_counter() - started) * 1000, 1),
    )
    # Deliberately NOT cleared here: Django's own "Not Found: ..." warning is logged by the outer
    # handler after we return, and it must still carry the ID. `_start` clears it next request.
    return response


@sync_and_async_middleware
def request_id_middleware(
    get_response: Callable[[HttpRequest], HttpResponse]
    | Callable[[HttpRequest], Awaitable[HttpResponse]],
) -> Callable[[HttpRequest], HttpResponse] | Callable[[HttpRequest], Awaitable[HttpResponse]]:
    # The app runs under ASGI, so Django may hand us an async or a sync `get_response`.
    if iscoroutinefunction(get_response):

        async def async_middleware(request: HttpRequest) -> HttpResponse:
            correlation_id, started = _start(request)
            response = await get_response(request)
            return _finish(request, response, correlation_id, started)

        return async_middleware

    def sync_middleware(request: HttpRequest) -> HttpResponse:
        correlation_id, started = _start(request)
        response = get_response(request)
        return _finish(request, response, correlation_id, started)  # type: ignore[arg-type]

    return sync_middleware
