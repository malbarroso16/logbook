from .base import *  # noqa: F401, F403

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Disable rate limiting in development/tests so the login endpoint isn't blocked
RATELIMIT_ENABLE = False
