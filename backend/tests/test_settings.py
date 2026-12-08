import os
import subprocess
import sys

import pytest


def run_django_check(
    env_overrides: dict[str, str], drop: tuple[str, ...] = ()
) -> subprocess.CompletedProcess[str]:
    env = {k: v for k, v in os.environ.items() if k not in drop}
    env.update(env_overrides)
    return subprocess.run(
        [sys.executable, "manage.py", "check"], env=env, capture_output=True, text=True, check=False
    )


def test_missing_database_url_fails_fast_with_a_clear_message() -> None:
    result = run_django_check(
        {"DJANGO_SETTINGS_MODULE": "config.settings.local", "SECRET_KEY": "x"},
        drop=("DATABASE_URL",),
    )

    assert result.returncode != 0
    assert "DATABASE_URL" in result.stderr


def test_missing_secret_key_fails_fast() -> None:
    result = run_django_check(
        {"DJANGO_SETTINGS_MODULE": "config.settings.local", "DATABASE_URL": "postgresql://u:p@h/d"},
        drop=("SECRET_KEY",),
    )

    assert result.returncode != 0
    assert "SECRET_KEY" in result.stderr


@pytest.mark.parametrize("bad", ["mysql://u:p@h/d", "not-a-url"])
def test_non_postgres_database_url_is_rejected(bad: str) -> None:
    result = run_django_check(
        {"DJANGO_SETTINGS_MODULE": "config.settings.local", "SECRET_KEY": "x", "DATABASE_URL": bad}
    )

    assert result.returncode != 0
    assert "DATABASE_URL" in result.stderr
