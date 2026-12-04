import logging
from datetime import timedelta

from django.core.cache import cache
from django.utils import timezone
from instagrapi.exceptions import ChallengeRequired

logger = logging.getLogger(__name__)

# Kept from when only the backfill paused, so a running cooldown survives the deploy.
COOLDOWN_CACHE_KEY = "instagram_backfill_cooldown"
GENERIC_COOLDOWN_HOURS = 24
CHALLENGE_COOLDOWN_HOURS = 48


def in_cooldown() -> bool:
    return cache.get(COOLDOWN_CACHE_KEY) is not None


def start_cooldown(hours: int = GENERIC_COOLDOWN_HOURS) -> None:
    """Pause every automated post after a failure instead of hammering Instagram."""
    until = timezone.now() + timedelta(hours=hours)
    cache.set(COOLDOWN_CACHE_KEY, until.isoformat(), timeout=hours * 60 * 60)
    logger.warning("Instagram posting paused until %s", until.isoformat())


def start_cooldown_after(error: Exception) -> None:
    start_cooldown(
        CHALLENGE_COOLDOWN_HOURS
        if isinstance(error, ChallengeRequired)
        else GENERIC_COOLDOWN_HOURS
    )


def cooldown_until() -> str:
    return cache.get(COOLDOWN_CACHE_KEY)
