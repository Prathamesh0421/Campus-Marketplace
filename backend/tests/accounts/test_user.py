import uuid

import pytest
from django.contrib.auth import authenticate, get_user_model
from django.db import IntegrityError, transaction

from accounts.models import User

pytestmark = pytest.mark.django_db


def make_user(email: str = "ana@uni.edu", **kwargs: object) -> User:
    return User.objects.create_user(
        email=email, password="s3cret-pass-123", display_name="Ana", **kwargs
    )


def test_auth_user_model_is_ours() -> None:
    assert get_user_model() is User


def test_create_user_sets_uuid_pk_lowercase_email_and_hashed_password() -> None:
    user = make_user("Ana@UNI.edu")

    assert isinstance(user.id, uuid.UUID)
    assert user.email == "ana@uni.edu"
    assert user.password != "s3cret-pass-123"  # hashed, never stored raw
    assert user.check_password("s3cret-pass-123")
    assert user.created_at is not None
    assert user.is_active and not user.is_staff and not user.is_superuser


def test_create_user_requires_email() -> None:
    with pytest.raises(ValueError):
        User.objects.create_user(email="", password="x", display_name="Ana")


def test_duplicate_email_differing_only_by_case_is_rejected_by_the_database() -> None:
    make_user("ana@uni.edu")
    # Bypass the manager (which lowercases) to prove the DB constraint itself holds.
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.bulk_create([User(email="ANA@uni.edu", display_name="Imposter")])


def test_login_is_case_insensitive() -> None:
    make_user("ana@uni.edu")

    assert authenticate(username="ANA@Uni.edu", password="s3cret-pass-123") is not None


def test_login_with_wrong_password_fails() -> None:
    make_user()

    assert authenticate(username="ana@uni.edu", password="wrong") is None


def test_create_superuser_is_staff_and_superuser() -> None:
    admin = User.objects.create_superuser(
        email="root@uni.edu", password="s3cret-pass-123", display_name="Root"
    )

    assert admin.is_staff and admin.is_superuser


def test_create_superuser_rejects_non_staff() -> None:
    with pytest.raises(ValueError):
        User.objects.create_superuser(
            email="root@uni.edu", password="x", display_name="Root", is_staff=False
        )


def test_admin_login_page_is_reachable(client: object) -> None:
    response = client.get("/admin/login/")  # type: ignore[attr-defined]

    assert response.status_code == 200


def test_argon2_is_the_primary_password_hasher_outside_tests() -> None:
    from config.settings.base import PASSWORD_HASHERS

    assert PASSWORD_HASHERS[0].endswith("Argon2PasswordHasher")
