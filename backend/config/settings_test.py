"""Settings for the pytest run. Everything not listed here comes from config.settings."""

import os

from .settings import *  # noqa: F401,F403
from .settings import BASE_DIR, DATABASES, REST_FRAMEWORK

# The suite runs on the host; the shared test stack publishes backend_db on 5434.
DATABASES["default"]["HOST"] = os.environ["TEST_DB_HOST"]
DATABASES["default"]["PORT"] = os.environ["TEST_DB_PORT"]

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "witz-tests",
    }
}

EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"null": {"class": "logging.NullHandler"}},
    "root": {"handlers": ["null"], "level": "CRITICAL"},
}

# Seeding writes real files and generates variants; keep them out of mediafiles/.
MEDIA_ROOT = BASE_DIR / os.environ["TEST_MEDIA_ROOT"]
SEO_DIR = BASE_DIR / os.environ["TEST_SEO_ROOT"]

# mediafiles/ is gitignored, so a fresh checkout has no logo to attach.
BRAND_DIR = BASE_DIR.parent / "images" / "brand"

# Views pin their own throttle_classes, so the rates are the only lever that
# disables them everywhere. A rate of None makes SimpleRateThrottle wave the
# request through. The `throttled` fixture puts the real rates back.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": dict.fromkeys(REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]),
}
