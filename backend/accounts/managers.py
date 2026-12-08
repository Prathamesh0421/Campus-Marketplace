from typing import TYPE_CHECKING, Any

from django.contrib.auth.models import BaseUserManager

if TYPE_CHECKING:
    from .models import User


class UserManager(BaseUserManager["User"]):
    def create_user(
        self, *, email: str, password: str | None, display_name: str, **extra: Any
    ) -> User:
        if not email:
            raise ValueError("Users must have an email address")
        # Lowercase the whole address (normalize_email only lowercases the domain) so the
        # stored value matches the lower(email) unique index.
        user = self.model(
            email=self.normalize_email(email).lower(), display_name=display_name, **extra
        )
        user.set_password(password)  # None makes the password unusable
        user.save(using=self._db)
        return user

    def create_superuser(
        self, *, email: str, password: str | None, display_name: str, **extra: Any
    ) -> User:
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        if not (extra["is_staff"] and extra["is_superuser"]):
            raise ValueError("Superuser needs is_staff=True and is_superuser=True")
        return self.create_user(email=email, password=password, display_name=display_name, **extra)

    def get_by_natural_key(self, username: str | None) -> User:
        # Login is case-insensitive: "Ana@Uni.edu" and "ana@uni.edu" are the same person.
        return self.get(email__iexact=username or "")
