from unittest.mock import patch

import pytest

from config.celery import celery
from jokes.joke_picture.image import ImageGenerationError
from jokes.tasks import create_joke_picture
from tests.support.factories import JokeFactory
from workflows.alerts import alert_failed_task

pytestmark = pytest.mark.django_db

PICTURE_TASK = "jokes.tasks.create_joke_picture"


@pytest.fixture
def admins(settings):
    settings.ADMINS = ["ops@example.com"]


def test_final_failure_mails_the_admins(admins, mailoutbox):
    assert alert_failed_task(
        PICTURE_TASK, "id-1", ValueError("boom"), ({"joke_id": 1},)
    )

    [mail] = mailoutbox
    assert mail.to == ["ops@example.com"]
    assert PICTURE_TASK in mail.subject
    assert "boom" in mail.body
    assert "'joke_id': 1" in mail.body


def test_repeated_failures_mail_once_per_hour(admins, mailoutbox):
    alert_failed_task(PICTURE_TASK, "id-1", ValueError("boom"), ())

    assert not alert_failed_task(PICTURE_TASK, "id-2", ValueError("boom"), ())
    assert len(mailoutbox) == 1


def test_tasks_outside_the_workflow_stay_quiet(admins, mailoutbox):
    assert not alert_failed_task(
        "joke_newsletter.tasks.send_single_email", "id-1", ValueError("boom"), ()
    )
    assert mailoutbox == []


def test_no_admins_no_mail(settings, mailoutbox):
    settings.ADMINS = []

    assert not alert_failed_task(PICTURE_TASK, "id-1", ValueError("boom"), ())
    assert mailoutbox == []


def test_a_failing_task_triggers_the_alert(admins, mailoutbox, monkeypatch):
    # propagating eager tasks raise before Celery sends task_failure, a worker does not
    monkeypatch.setattr(celery.conf, "task_eager_propagates", False)
    joke = JokeFactory()

    with (
        patch(
            "jokes.joke_picture.joke_picture.generateJokePicturePrompt",
            return_value="prompt",
        ),
        patch(
            "jokes.joke_picture.joke_picture.generate_image_content",
            side_effect=ImageGenerationError("400 bad prompt"),
        ),
    ):
        result = create_joke_picture.delay({"joke_id": joke.id})

    assert result.failed()

    [mail] = mailoutbox
    assert "400 bad prompt" in mail.body
