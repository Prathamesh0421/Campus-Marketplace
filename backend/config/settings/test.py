import os

# Set before base.py reads it, so tests need no .env SECRET_KEY.
os.environ.setdefault("SECRET_KEY", "test-only-not-a-secret")

from .base import *  # noqa: E402, F403

# Argon2 is deliberately slow; tests create many users, so use a fast hasher.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
