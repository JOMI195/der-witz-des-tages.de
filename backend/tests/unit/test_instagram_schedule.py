from datetime import date, timedelta

from django.utils import timezone

from socials_sharing.models import InstagramShare
from socials_sharing.schedule import (
    FEED_WINDOW,
    LATEST_STORY,
    STORY_DELAY_MINUTES,
    planned_times,
)

FEED = InstagramShare.FEED
STORY = InstagramShare.STORY
DAYS = [date(2026, 1, 1) + timedelta(days=offset) for offset in range(120)]


def test_plan_is_the_same_on_every_call():
    assert planned_times(date(2026, 3, 29)) == planned_times(date(2026, 3, 29))


def test_feed_lands_inside_the_window_on_its_day():
    for day in DAYS:
        feed_at = timezone.localtime(planned_times(day)[FEED])

        assert feed_at.date() == day
        assert FEED_WINDOW[0] <= feed_at.time() <= FEED_WINDOW[1]


def test_story_follows_the_feed_but_not_too_late():
    for day in DAYS:
        planned = planned_times(day)
        delay = planned[STORY] - planned[FEED]

        assert delay <= timedelta(minutes=STORY_DELAY_MINUTES[1])
        assert timezone.localtime(planned[STORY]).time() <= LATEST_STORY
        assert delay > timedelta(0)


def test_publish_time_moves_by_hours_across_days():
    hours = {timezone.localtime(planned_times(day)[FEED]).hour for day in DAYS}

    assert len(hours) >= 8
