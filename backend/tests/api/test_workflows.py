from unittest.mock import patch

import pytest

pytestmark = pytest.mark.django_db

TRIGGER = "/api/workflows/trigger-workflows/"


def test_is_admin_only(alice, client):
    assert client.post(TRIGGER, {"workflow_type": "full"}).status_code == 401
    assert alice.post(TRIGGER, {"workflow_type": "full"}).status_code == 403


def test_unknown_workflow_type_is_rejected(admin):
    response = admin.post(TRIGGER, {"workflow_type": "nope"}, format="json")

    assert response.status_code == 400


@pytest.mark.parametrize(
    "workflow_type,task,args",
    [
        ("full", "joke_of_the_day_full_workflow", ()),
        ("FULL", "joke_of_the_day_full_workflow", ()),
        (
            "full_specific",
            "joke_of_the_day_full_workflow_specific",
            (["a@der-witz-des-tages.local"],),
        ),
        (
            "email_only_specific",
            "joke_of_the_day_email_only_workflow_specific",
            (["a@der-witz-des-tages.local"],),
        ),
    ],
)
def test_starts_the_matching_workflow(admin, workflow_type, task, args):
    with patch(f"workflows.views.{task}.delay") as delay:
        response = admin.post(
            TRIGGER,
            {
                "workflow_type": workflow_type,
                "recipient_emails": ["a@der-witz-des-tages.local"],
            },
            format="json",
        )

    assert response.status_code == 200
    delay.assert_called_once_with(*args)


def test_a_broker_failure_is_reported(admin):
    with patch(
        "workflows.views.joke_of_the_day_full_workflow.delay",
        side_effect=RuntimeError("broker down"),
    ):
        response = admin.post(TRIGGER, {"workflow_type": "full"}, format="json")

    assert response.status_code == 500
