from typing import Any

import pytest
from django.test import Client

pytestmark = pytest.mark.urls("tests.urls_errors")

ENVELOPE_KEYS = {"code", "message", "field_errors", "correlation_id", "retryable", "details"}


def error_of(response: Any) -> dict[str, Any]:
    body = response.json()
    assert set(body) == {"error"}
    assert set(body["error"]) == ENVELOPE_KEYS
    error: dict[str, Any] = body["error"]
    return error


def test_success_is_not_wrapped(client: Client) -> None:
    assert client.get("/api/ok/").json() == {"ok": True}


def test_validation_error_fills_field_errors(client: Client) -> None:
    response = client.post("/api/ok/", {"title": "ab"}, content_type="application/json")
    error = error_of(response)
    assert response.status_code == 400
    assert error["code"] == "VALIDATION_ERROR"
    assert error["field_errors"] == {"title": ["Ensure this field has at least 3 characters."]}
    assert error["retryable"] is False


def test_missing_field_is_a_validation_error(client: Client) -> None:
    response = client.post("/api/ok/", {}, content_type="application/json")
    assert error_of(response)["field_errors"] == {"title": ["This field is required."]}


def test_malformed_json_is_400_not_a_stack_trace(client: Client) -> None:
    response = client.post("/api/ok/", "{not json", content_type="application/json")
    assert response.status_code == 400
    assert error_of(response)["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize(
    ("path", "status", "code"),
    [
        ("/api/unauthenticated/", 401, "NOT_AUTHENTICATED"),
        ("/api/forbidden/", 403, "PERMISSION_DENIED"),
        ("/api/missing/", 404, "NOT_FOUND"),
        ("/api/django-404/", 404, "NOT_FOUND"),
        ("/api/no-such-route/", 404, "NOT_FOUND"),
    ],
)
def test_standard_errors_map_to_spec_codes(
    client: Client, path: str, status: int, code: str
) -> None:
    response = client.get(path)
    assert response.status_code == status
    assert error_of(response)["code"] == code


def test_throttled_is_retryable_with_retry_after_header(client: Client) -> None:
    response = client.get("/api/throttled/")
    assert response.status_code == 429
    assert error_of(response)["code"] == "RATE_LIMITED"
    assert error_of(response)["retryable"] is True
    assert response["Retry-After"] == "8"  # 7.2 s rounded up, never down


def test_app_error_subclass_keeps_its_code_status_and_details(client: Client) -> None:
    response = client.get("/api/conflict/")
    error = error_of(response)
    assert response.status_code == 409
    assert error["code"] == "VERSION_CONFLICT"
    assert error["details"] == {"current_version": 7}


def test_unhandled_exception_is_500_without_leaking_internals(client: Client) -> None:
    response = client.get("/api/boom/")
    error = error_of(response)
    assert response.status_code == 500
    assert error["code"] == "INTERNAL_ERROR"
    assert "hunter2" not in response.content.decode()
    assert "Traceback" not in response.content.decode()


def test_wrong_method_is_method_not_allowed_with_allow_header(client: Client) -> None:
    response = client.delete("/api/ok/")
    error = error_of(response)
    assert response.status_code == 405
    assert error["code"] == "METHOD_NOT_ALLOWED"  # ADR 0002
    assert error["retryable"] is False
    assert set(response["Allow"].replace(" ", "").split(",")) >= {"GET", "POST"}
