import io
import json
import logging
from collections.abc import Callable, Iterator
from typing import Any

import pytest
import structlog
from django.test import Client

from common.logging import REDACTED, redact_sensitive

pytestmark = pytest.mark.urls("tests.urls_errors")


LogLines = Callable[[], list[dict[str, Any]]]


@pytest.fixture
def log_lines() -> Iterator[LogLines]:
    """Capture what the real root handler would print, using its real (JSON) formatter."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.getLogger().handlers[0].formatter)
    logging.getLogger().addHandler(handler)
    yield lambda: [json.loads(line) for line in stream.getvalue().splitlines() if line]
    logging.getLogger().removeHandler(handler)


def test_request_log_line_is_json_with_correlation_id(client: Client, log_lines: LogLines) -> None:
    client.get("/api/ok/", headers={"X-Request-ID": "trace-0002"})
    entry = next(line for line in log_lines() if line["event"] == "request_finished")
    assert entry["correlation_id"] == "trace-0002"
    assert entry["status"] == 200
    assert entry["route"] == "api/ok/"
    assert {"timestamp", "level", "latency_ms"} <= set(entry)


def test_unhandled_error_is_logged_with_traceback_and_correlation_id(
    client: Client, log_lines: LogLines
) -> None:
    client.get("/api/boom/", headers={"X-Request-ID": "trace-0003"})
    entry = next(line for line in log_lines() if line["event"] == "unhandled_exception")
    assert entry["correlation_id"] == "trace-0003"
    assert "RuntimeError" in entry["exception"]


def test_standard_library_loggers_also_get_json_and_the_id(log_lines: LogLines) -> None:
    structlog.contextvars.bind_contextvars(correlation_id="trace-0004")
    try:
        logging.getLogger("django.test").warning("from stdlib")
    finally:
        structlog.contextvars.clear_contextvars()
    entry = next(line for line in log_lines() if line["event"] == "from stdlib")
    assert entry["correlation_id"] == "trace-0004"


def test_secrets_are_redacted_at_any_depth() -> None:
    event = {
        "event": "login",
        "password": "hunter2",
        "Authorization": "Bearer abc",
        "user": {"email": "a@b.edu", "name": "Ada", "tokens": [{"refresh-token": "r"}]},
        "tokens_used": 42,
    }
    result = redact_sensitive(None, "info", event)
    assert result["password"] == REDACTED
    assert result["Authorization"] == REDACTED
    assert result["user"]["email"] == REDACTED
    assert result["user"]["name"] == "Ada"
    assert result["user"]["tokens"][0]["refresh-token"] == REDACTED
    assert result["tokens_used"] == 42  # exact-name match: usage counters stay visible
    assert result["event"] == "login"
    assert event["password"] == "hunter2"  # the input is not mutated


def test_django_request_warnings_logged_after_the_middleware_also_carry_the_id(
    client: Client, log_lines: LogLines
) -> None:
    # Django's own "Not Found: ..." warning is emitted by the outer handler, after our middleware
    # has returned, so the ID must still be bound at that point.
    client.get("/api/missing/", headers={"X-Request-ID": "trace-0005"})
    entry = next(line for line in log_lines() if line["event"].startswith("Not Found"))
    assert entry["correlation_id"] == "trace-0005"
