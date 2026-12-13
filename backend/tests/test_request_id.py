import re

import pytest
from django.test import Client

pytestmark = pytest.mark.urls("tests.urls_errors")


def test_valid_client_id_is_echoed(client: Client) -> None:
    response = client.get("/api/ok/", headers={"X-Request-ID": "abc12345-xyz"})
    assert response["X-Request-ID"] == "abc12345-xyz"


def test_missing_id_is_generated(client: Client) -> None:
    assert re.fullmatch(r"[0-9a-f]{32}", client.get("/api/ok/")["X-Request-ID"])


@pytest.mark.parametrize(
    "bad", ["short", "has space in it", "x" * 65, "line\\nbreak-123", "{json:1234}"]
)
def test_malformed_id_is_replaced(client: Client, bad: str) -> None:
    response = client.get("/api/ok/", headers={"X-Request-ID": bad})
    assert response["X-Request-ID"] != bad
    assert re.fullmatch(r"[0-9a-f]{32}", response["X-Request-ID"])


def test_header_and_envelope_share_one_id_on_errors(client: Client) -> None:
    response = client.get("/api/missing/", headers={"X-Request-ID": "trace-0001"})
    assert response["X-Request-ID"] == "trace-0001"
    assert response.json()["error"]["correlation_id"] == "trace-0001"


def test_ids_do_not_leak_between_requests(client: Client) -> None:
    client.get("/api/ok/", headers={"X-Request-ID": "first-request"})
    second = client.get("/api/missing/")
    assert second.json()["error"]["correlation_id"] == second["X-Request-ID"] != "first-request"
