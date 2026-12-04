import random

from django.conf import settings
from django.core.cache import cache

from config.celery import celery
from jokes.joke_of_the_day.joke_of_the_day import (
    get_todays_joke_of_the_day,
    joke_data_for,
    joke_of_the_day_from,
)
from socials_sharing import backfill, schedule
from socials_sharing.cooldown import in_cooldown
from socials_sharing.instagram.instagram import share_on_instagramm

SHARE_LOCK_SECONDS = 30 * 60
SHARE_JITTER_SECONDS = 9 * 60


@celery.task
def share_on_socials(joke_data=None, kind=None, *args, **kwargs):
    share_on_instagramm(joke_of_the_day_from(joke_data), kinds=[kind] if kind else None)


@celery.task
def share_on_socials_instagram(*args, **kwargs):
    share_on_instagramm()


@celery.task
def dispatch_daily_instagram_share(*args, **kwargs):
    """
    Beat polls this through the day. Feed and story each go out at the time
    socials_sharing.schedule planned for the day, one per run, plus a few minutes
    of jitter. The jitter stays far below the broker's one hour visibility
    timeout, so a delayed task is never delivered twice.
    """
    if not settings.PRODUCTION:
        return {"skipped": "not production"}

    if in_cooldown():
        return {"skipped": "cooldown"}

    joke_of_the_day = get_todays_joke_of_the_day()
    if joke_of_the_day is None:
        return {"skipped": "no joke of the day"}

    due = schedule.due_kinds(joke_of_the_day)
    if not due:
        return {"skipped": "nothing due"}

    kind = due[0]
    if not cache.add(f"instagram-share:{joke_of_the_day.pk}", kind, SHARE_LOCK_SECONDS):
        return {"skipped": "share in flight"}

    countdown = random.randint(0, SHARE_JITTER_SECONDS)
    share_on_socials.apply_async(
        (joke_data_for(joke_of_the_day), kind), countdown=countdown
    )
    return {"kind": kind, "scheduled_in_seconds": countdown}


@celery.task
def backfill_instagram_feed(*args, **kwargs):
    """
    Posts one missed joke of the day to the feed, rate limited by socials_sharing.backfill.

    Beat fires this in a few fixed slots; the jitter keeps the posts off a
    round-number schedule and the budget check makes the surplus slots no-ops.
    """
    if not settings.PRODUCTION:
        return {"skipped": "not production"}

    return backfill.post_next()


@celery.task
def dispatch_instagram_backfill(*args, **kwargs):
    if not settings.PRODUCTION:
        return {"skipped": "not production"}

    if in_cooldown() or backfill.remaining_budget() <= 0:
        return {"skipped": "nothing scheduled"}

    countdown = random.randint(0, 45 * 60)
    backfill_instagram_feed.apply_async(countdown=countdown)

    return {"scheduled_in_seconds": countdown}
