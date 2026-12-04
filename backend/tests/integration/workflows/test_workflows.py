from datetime import timedelta
from unittest.mock import patch

import pytest
from celery.exceptions import Retry
from django.db.models import F

from jokes.joke_of_the_day.joke_of_the_day import (
    get_latest_joke_of_the_day,
    get_todays_joke_of_the_day,
)
from jokes.joke_picture.image import TransientImageGenerationError
from jokes.models import JokeOfTheDay, JokePicture, ShareableImage
from tests.support.helpers.images import image_bytes
from workflows.tasks import (
    catch_up_joke_of_the_day,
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
        ) as image_api,
        patch(
            "jokes.tasks.capture_screenshot", return_value=image_bytes(size=(54, 54))
        ),
        patch("socials_sharing.tasks.share_on_instagramm") as instagram,
    ):
        yield {"image_api": image_api, "instagram": instagram}


@pytest.fixture
def new_day():
    """The seed picks today's joke already; move every pick back a day."""
    JokeOfTheDay.objects.update(created_at=F("created_at") - timedelta(days=1))


def test_full_workflow_runs_every_step_in_order(outside_world, new_day, mailoutbox):
    before = JokeOfTheDay.objects.count()

    joke_of_the_day_full_workflow()

    assert JokeOfTheDay.objects.count() == before + 1
    joke_of_the_day = get_latest_joke_of_the_day()
    joke = joke_of_the_day.joke
    assert joke.joke_picture.image
    assert joke.shareable_image.image
    assert joke_of_the_day.newsletter_sent_at is not None
    assert mailoutbox
    assert all(joke.text in mail.body for mail in mailoutbox)
    outside_world["instagram"].assert_called_once_with(joke_of_the_day)


def test_rerunning_the_workflow_on_the_same_day_repeats_nothing(
    outside_world, new_day, mailoutbox
):
    before = JokeOfTheDay.objects.count()
    joke_of_the_day_full_workflow()
    sent = len(mailoutbox)

    joke_of_the_day_full_workflow()

    assert JokeOfTheDay.objects.count() == before + 1
    assert len(mailoutbox) == sent
    outside_world["image_api"].assert_called_once()
    outside_world["instagram"].assert_called_once()


def test_without_picture_newsletter_and_shareable_wait_for_the_catch_up(
    outside_world, new_day, mailoutbox
):
    outside_world["image_api"].side_effect = TransientImageGenerationError("500")

    with pytest.raises(Retry):
        joke_of_the_day_full_workflow()

    joke = get_todays_joke_of_the_day().joke
    assert not JokePicture.objects.filter(joke=joke).exists()
    assert not ShareableImage.objects.filter(joke=joke).exists()
    assert mailoutbox == []
    outside_world["instagram"].assert_not_called()

    outside_world["image_api"].side_effect = None
    catch_up_joke_of_the_day()

    joke_of_the_day = get_todays_joke_of_the_day()
    assert joke_of_the_day.joke == joke
    assert joke.joke_picture.image
    assert ShareableImage.objects.filter(joke=joke).exists()
    assert joke_of_the_day.newsletter_sent_at is not None
    assert mailoutbox
    outside_world["instagram"].assert_called_once_with(joke_of_the_day)


def test_catch_up_starts_the_full_workflow_when_nothing_was_picked(
    outside_world, new_day
):
    before = JokeOfTheDay.objects.count()

    catch_up_joke_of_the_day()

    assert JokeOfTheDay.objects.count() == before + 1
    assert get_todays_joke_of_the_day().joke.shareable_image.image


def test_catch_up_on_a_finished_day_does_nothing(outside_world, new_day, mailoutbox):
    joke_of_the_day_full_workflow()
    sent = len(mailoutbox)

    result = catch_up_joke_of_the_day()

    assert result["dispatched"] == []
    assert len(mailoutbox) == sent


def test_email_only_workflow_resends_an_existing_joke(outside_world, mailoutbox):
    before = JokeOfTheDay.objects.count()

    joke_of_the_day_email_only_workflow_specific(
        ["seed.newsletter.active@der-witz-des-tages.local"]
    )

    assert JokeOfTheDay.objects.count() == before
    assert [mail.to for mail in mailoutbox] == [
        ["seed.newsletter.active@der-witz-des-tages.local"]
    ]
