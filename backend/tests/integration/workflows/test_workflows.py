from unittest.mock import patch

import pytest

from jokes.joke_of_the_day.joke_of_the_day import get_latest_joke_of_the_day
from jokes.models import JokeOfTheDay
from tests.support.helpers.images import image_bytes
from workflows.tasks import (
    joke_of_the_day_email_only_workflow_specific,
    joke_of_the_day_full_workflow,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def outside_world(media_root, settings, tmp_path):
    """Every network boundary of the daily workflow, replaced."""
    settings.SEO_DIR = tmp_path
    with (
        patch(
            "jokes.joke_picture.joke_picture.generateJokePicturePrompt",
            return_value="prompt",
        ),
        patch(
            "jokes.joke_picture.joke_picture.generate_image_content",
            return_value=image_bytes(size=(900, 900)),
        ),
        patch(
            "jokes.tasks.capture_screenshot", return_value=image_bytes(size=(54, 54))
        ),
        patch("socials_sharing.tasks.share_on_instagramm") as instagram,
    ):
        yield instagram


def test_full_workflow_runs_every_step_in_order(outside_world, mailoutbox):
    before = JokeOfTheDay.objects.count()

    joke_of_the_day_full_workflow()

    assert JokeOfTheDay.objects.count() == before + 1
    joke = get_latest_joke_of_the_day().joke
    assert joke.joke_picture.image
    assert joke.shareable_image.image
    assert mailoutbox
    assert all(joke.text in mail.body for mail in mailoutbox)
    outside_world.assert_called_once_with()


def test_email_only_workflow_resends_an_existing_joke(outside_world, mailoutbox):
    before = JokeOfTheDay.objects.count()

    joke_of_the_day_email_only_workflow_specific(
        ["seed.newsletter.active@der-witz-des-tages.local"]
    )

    assert JokeOfTheDay.objects.count() == before
    assert [mail.to for mail in mailoutbox] == [
        ["seed.newsletter.active@der-witz-des-tages.local"]
    ]
