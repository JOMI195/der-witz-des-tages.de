from io import StringIO

import pytest
from django.core.management import call_command

from config.celery import celery
from config.celeryconfig import beat_schedule

pytestmark = pytest.mark.django_db


def test_system_checks_pass():
    call_command("check", fail_level="WARNING")


def test_models_and_migrations_agree():
    call_command("makemigrations", "--check", "--dry-run", stdout=StringIO())


@pytest.mark.parametrize("entry", sorted(beat_schedule))
def test_beat_schedule_points_at_registered_tasks(entry):
    assert beat_schedule[entry]["task"] in celery.tasks


def test_seeding_is_idempotent():
    from jokes.models import Joke, JokeOfTheDay, JokePicture
    from user_core.models import User

    counts = lambda: (  # noqa: E731
        User.objects.count(),
        Joke.objects.count(),
        JokeOfTheDay.objects.count(),
        JokePicture.objects.count(),
    )
    before = counts()

    call_command("seed_dev_data", verbosity=0)

    assert counts() == before
