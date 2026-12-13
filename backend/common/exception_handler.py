"""DRF exception handler: every non-2xx API response uses the SPEC §7.1 error envelope.

Flow: any exception -> `_to_app_error` (translate) -> `_envelope` (shape) -> Response.
"""

import math
from typing import Any

import structlog
from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import set_rollback

from .errors import AppError, ErrorCode

log = structlog.get_logger(__name__)


def _plain(detail: Any) -> Any:
    """DRF wraps messages in `ErrorDetail`; turn the whole structure into plain str/list/dict."""
    if isinstance(detail, dict):
        return {key: _plain(value) for key, value in detail.items()}
    if isinstance(detail, list):
        return [_plain(value) for value in detail]
    return str(detail)


def _to_app_error(exc: Exception) -> AppError:
    if isinstance(exc, AppError):
        return exc
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, DjangoPermissionDenied):
        exc = exceptions.PermissionDenied()

    if isinstance(exc, exceptions.ValidationError):
        detail = _plain(exc.detail)
        field_errors = detail if isinstance(detail, dict) else {"non_field_errors": detail}
        return _build(ErrorCode.VALIDATION_ERROR, 400, "Some fields are invalid.", field_errors)
    if isinstance(exc, exceptions.NotAuthenticated | exceptions.AuthenticationFailed):
        return _build(ErrorCode.NOT_AUTHENTICATED, 401, "Authentication is required.")
    if isinstance(exc, exceptions.PermissionDenied):
        return _build(ErrorCode.PERMISSION_DENIED, 403, "You do not have permission to do that.")
    if isinstance(exc, exceptions.NotFound):
        return _build(ErrorCode.NOT_FOUND, 404, "Not found.")
    if isinstance(exc, exceptions.MethodNotAllowed):
        # DRF already sets the `Allow` header listing the methods this endpoint accepts.
        return _build(ErrorCode.METHOD_NOT_ALLOWED, 405, "This method is not allowed here.")
    if isinstance(exc, exceptions.Throttled):
        return _build(ErrorCode.RATE_LIMITED, 429, "Too many requests.", retryable=True)
    if isinstance(exc, exceptions.APIException) and exc.status_code < 500:
        # Malformed JSON, wrong media type... SPEC's code list is closed, so these share
        # VALIDATION_ERROR and keep their own HTTP status (405 has its own code, ADR 0002).
        return _build(ErrorCode.VALIDATION_ERROR, exc.status_code, str(exc.detail))

    # Anything else is a bug. The client gets no detail; the server log gets the traceback.
    log.exception("unhandled_exception")
    return _build(ErrorCode.INTERNAL_ERROR, 500, "Something went wrong on our side.")


def _build(
    code: ErrorCode,
    status_code: int,
    message: str,
    field_errors: dict[str, Any] | None = None,
    *,
    retryable: bool = False,
) -> AppError:
    error = AppError(message, field_errors=field_errors, retryable=retryable)
    error.code = code
    error.status_code = status_code
    return error


def _envelope(error: AppError) -> dict[str, Any]:
    return {
        "error": {
            "code": error.code.value,
            "message": error.message,
            "field_errors": error.field_errors,
            "correlation_id": structlog.contextvars.get_contextvars().get("correlation_id"),
            "retryable": error.retryable,
            "details": error.details,
        }
    }


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response:
    error = _to_app_error(exc)
    set_rollback()  # undo the request's database writes if ATOMIC_REQUESTS is on
    response = Response(_envelope(error), status=error.status_code)
    if isinstance(exc, exceptions.Throttled):
        wait: float | None = getattr(exc, "wait", None)  # missing from the DRF type stubs
        if wait is not None:
            response["Retry-After"] = str(math.ceil(wait))
    return response
