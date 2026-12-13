"""OpenAPI pieces that are not generated from views.

The error envelope is raised by the exception handler, not returned by any view, so
drf-spectacular cannot discover it. We declare it once here; the generated TypeScript client
(S1-08) then gets an `ErrorResponse` type.
"""

from typing import Any

ERROR_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["error"],
    "properties": {
        "error": {
            "type": "object",
            "required": [
                "code",
                "message",
                "field_errors",
                "correlation_id",
                "retryable",
                "details",
            ],
            "properties": {
                "code": {"type": "string", "example": "VERSION_CONFLICT"},
                "message": {"type": "string"},
                "field_errors": {
                    "type": "object",
                    "additionalProperties": {"type": "array", "items": {"type": "string"}},
                },
                "correlation_id": {"type": "string", "nullable": True},
                "retryable": {"type": "boolean"},
                "details": {"type": "object", "additionalProperties": True},
            },
        }
    },
}

SPECTACULAR_SETTINGS: dict[str, Any] = {
    "TITLE": "Campus Marketplace API",
    "DESCRIPTION": "Student-only peer marketplace. Every non-2xx response is an `ErrorResponse`.",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "APPEND_COMPONENTS": {"schemas": {"ErrorResponse": ERROR_RESPONSE_SCHEMA}},
}
