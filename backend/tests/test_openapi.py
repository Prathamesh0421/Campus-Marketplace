import importlib
from collections.abc import Iterator

import pytest
from django.core.management import call_command
from django.test import Client
from django.urls import clear_url_caches

import config.urls


@pytest.fixture
def docs_enabled(settings) -> Iterator[None]:  # type: ignore[no-untyped-def]
    """urlpatterns are built at import time from the flag, so rebuild them around each test."""

    def build(flag: bool) -> None:
        settings.EXPOSE_API_DOCS = flag
        importlib.reload(config.urls)
        clear_url_caches()

    build(True)
    yield
    build(False)


def test_schema_and_docs_are_served_when_enabled(client: Client, docs_enabled: None) -> None:
    schema = client.get("/api/schema/")
    assert schema.status_code == 200
    assert b"ErrorResponse" in schema.content
    assert client.get("/api/docs/").status_code == 200


def test_schema_and_docs_are_hidden_when_disabled(client: Client) -> None:
    for path in ("/api/schema/", "/api/docs/"):
        response = client.get(path)
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "NOT_FOUND"


def test_generated_schema_validates(tmp_path) -> None:  # type: ignore[no-untyped-def]
    call_command("spectacular", "--validate", "--fail-on-warn", file=str(tmp_path / "schema.yml"))
