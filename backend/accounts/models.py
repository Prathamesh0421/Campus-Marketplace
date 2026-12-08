from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.db.models.functions import Lower

from common.models import UUIDTimestampedModel

from .managers import UserManager


class User(UUIDTimestampedModel, AbstractBaseUser, PermissionsMixin):
    # unique=True is required by Django's system check for USERNAME_FIELD; the Lower()
    # constraint below is what actually enforces case-insensitive uniqueness (SPEC §6.1).
    email = models.EmailField(max_length=254, unique=True)
    display_name = models.CharField(max_length=80)
    verified_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    email_notifications = models.BooleanField(default=True)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["display_name"]

    class Meta:
        db_table = "users"
        constraints = [
            models.UniqueConstraint(Lower("email"), name="users_email_lower_uniq"),
        ]

    def __str__(self) -> str:
        return self.email
