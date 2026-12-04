import random
from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.utils import timezone

from jokes.joke_of_the_day.media import has_shareable_image
from jokes.models import Joke, JokeOfTheDay
from socials_sharing.instagram.instagram import pending_kinds
from socials_sharing.models import InstagramShare

FEED_WINDOW = (time(9, 0), time(20, 0))
STORY_DELAY_MINUTES = (20, 150)
LATEST_STORY = time(22, 30)
MIN_GAP = timedelta(minutes=90)
MIN_GAP_SAME_JOKE = timedelta(minutes=STORY_DELAY_MINUTES[0])


def local_datetime(day: date, at: time) -> datetime:
    return timezone.make_aware(datetime.combine(day, at))


def planned_times(day: date) -> dict[str, datetime]:
    """
    When the day's feed post and story go out. Seeded by the day, so every
    dispatcher run agrees on the same times without storing them.
    """
    rng = random.Random(f"{day.isoformat()}:{settings.SECRET_KEY}")
    window_start, window_end = (local_datetime(day, at) for at in FEED_WINDOW)

    feed_at = window_start + timedelta(
        seconds=rng.uniform(0, (window_end - window_start).total_seconds())
    )
    story_at = min(
        feed_at + timedelta(minutes=rng.uniform(*STORY_DELAY_MINUTES)),
        local_datetime(day, LATEST_STORY),
    )

    return {InstagramShare.FEED: feed_at, InstagramShare.STORY: story_at}


def image_ready(joke: Joke, kind: str) -> bool:
    if not has_shareable_image(joke):
        return False
    if kind == InstagramShare.STORY:
        return bool(joke.shareable_image.story_image)
    return True


def posted_recently(joke: Joke, now: datetime) -> bool:
    recent = InstagramShare.objects.filter(posted_at__gte=now - MIN_GAP)
    return (
        recent.exclude(joke=joke).exists()
        or recent.filter(joke=joke, posted_at__gte=now - MIN_GAP_SAME_JOKE).exists()
    )


def due_kinds(joke_of_the_day: JokeOfTheDay, now: datetime | None = None) -> list[str]:
    now = now or timezone.now()
    joke = joke_of_the_day.joke

    if posted_recently(joke, now):
        return []

    planned = planned_times(timezone.localtime(joke_of_the_day.created_at).date())
    return [
        kind
        for kind in pending_kinds(joke_of_the_day)
        if planned[kind] <= now and image_ready(joke, kind)
    ]
