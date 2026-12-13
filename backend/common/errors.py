"""The API's error vocabulary: the closed list of codes (SPEC §7.1) and the base exception.

Services raise `AppError` subclasses; the exception handler turns them into the response envelope.
Keeping this module free of DRF/HTTP imports means services can raise errors without knowing
how they are rendered.
"""

from enum import StrEnum
from typing import Any


class ErrorCode(StrEnum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    NOT_AUTHENTICATED = "NOT_AUTHENTICATED"
    EMAIL_NOT_VERIFIED = "EMAIL_NOT_VERIFIED"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    BLOCKED = "BLOCKED"
    NOT_FOUND = "NOT_FOUND"
    METHOD_NOT_ALLOWED = "METHOD_NOT_ALLOWED"  # ADR 0002
    VERSION_CONFLICT = "VERSION_CONFLICT"
    INVALID_TRANSITION = "INVALID_TRANSITION"
    IDEMPOTENCY_KEY_REUSED = "IDEMPOTENCY_KEY_REUSED"
    IDEMPOTENCY_IN_PROGRESS = "IDEMPOTENCY_IN_PROGRESS"
    PRECONDITION_REQUIRED = "PRECONDITION_REQUIRED"
    RATE_LIMITED = "RATE_LIMITED"
    DEPENDENCY_UNAVAILABLE = "DEPENDENCY_UNAVAILABLE"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class AppError(Exception):
    """Base class for every error we deliberately send to a client.

    Subclasses set `code`, `status_code` and `default_message` as class attributes, so a domain
    error such as `VersionConflict` is one small class (added by the ticket that needs it).
    """

    code: ErrorCode = ErrorCode.INTERNAL_ERROR
    status_code: int = 500
    default_message: str = "Something went wrong."
    retryable: bool = False

    def __init__(
        self,
        message: str | None = None,
        *,
        field_errors: dict[str, Any] | None = None,
        details: dict[str, Any] | None = None,
        retryable: bool | None = None,
    ) -> None:
        self.message = message or self.default_message
        self.field_errors = field_errors or {}
        self.details = details or {}
        if retryable is not None:
            self.retryable = retryable
        super().__init__(self.message)
