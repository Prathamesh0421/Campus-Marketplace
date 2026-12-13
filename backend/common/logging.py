"""structlog setup: every log line is one JSON object, with the correlation ID and secrets redacted.

Both our own `structlog` loggers and the standard-library loggers (Django, DRF, uvicorn) go
through the same processor chain, so no line escapes the format.
"""

import logging.config
from typing import Any

import structlog
from structlog.types import EventDict, Processor

# Exact key names (lower-case, "-" treated as "_"). Exact match, not substring, so that a
# legitimate field such as `tokens_used` (Gemini usage, SPEC §14) is not hidden by mistake.
SENSITIVE_KEYS = frozenset(
    {
        "password",
        "new_password",
        "token",
        "access_token",
        "refresh_token",
        "access",
        "refresh",
        "authorization",
        "cookie",
        "set_cookie",
        "secret",
        "api_key",
        "email",
        "body",
    }
)
REDACTED = "[REDACTED]"


def _redact(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: REDACTED
            if isinstance(key, str) and key.lower().replace("-", "_") in SENSITIVE_KEYS
            else _redact(item)
            for key, item in value.items()
        }
    if isinstance(value, list | tuple):
        return [_redact(item) for item in value]
    return value


def redact_sensitive(_logger: Any, _method: str, event_dict: EventDict) -> EventDict:
    """Processor: blank out secret values (engineering rule 8), however deeply nested."""
    return dict(_redact(event_dict))


def configure_logging() -> None:
    shared: list[Processor] = [
        structlog.contextvars.merge_contextvars,  # adds correlation_id bound by the middleware
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        redact_sensitive,
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    structlog.configure(
        processors=[*shared, structlog.stdlib.ProcessorFormatter.wrap_for_formatter],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "json": {
                    "()": structlog.stdlib.ProcessorFormatter,
                    # Runs only on records that did NOT come from structlog (Django, uvicorn...).
                    "foreign_pre_chain": shared,
                    "processors": [
                        structlog.stdlib.ProcessorFormatter.remove_processors_meta,
                        structlog.processors.JSONRenderer(),
                    ],
                }
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "json",
                }
            },
            "root": {"handlers": ["console"], "level": "INFO"},
            "loggers": {
                # uvicorn installs its own plain-text handlers; hand its lines to the root handler.
                "uvicorn": {"handlers": [], "propagate": True},
                "uvicorn.error": {"handlers": [], "propagate": True},
                # Silenced: it cannot carry the correlation ID. Our middleware logs
                # `request_finished` for every request instead.
                "uvicorn.access": {"handlers": [], "propagate": False},
            },
        }
    )
