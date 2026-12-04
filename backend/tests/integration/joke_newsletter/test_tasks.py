from datetime import timedelta
from unittest.mock import patch

import pytest
from django.utils import timezone

from joke_newsletter.models import NewsletterReciever
from joke_newsletter.tasks import delete_inactive_newsletter_recipients, send_newsletter
from jokes.joke_of_the_day.joke_of_the_day import get_latest_joke_of_the_day
from jokes.models import Joke
from tests.support import seed
from tests.support.factories import JokeFactory, NewsletterRecieverFactory

pytestmark = pytest.mark.django_db


def latest_joke():
    return Joke.objects.get(text=seed.latest_joke_of_the_day()["text"])


def test_sends_the_joke_to_every_active_reciever(mailoutbox):
    active = set(
        NewsletterReciever.objects.filter(is_active=True).values_list(
            "email", flat=True
        )
    )

    result = send_newsletter({"joke_id": latest_joke().id})

    assert result["subscriber_count"] == len(active)
    assert {mail.to[0] for mail in mailoutbox} == active
    mail = mailoutbox[0]
    assert mail.subject == "Dein Flach-/ Wortwitz des Tages"
    assert latest_joke().text in mail.body
    assert "joke-newsletter/newsletter-recievers/unsubscribe/" in mail.body
    assert {attachment.get_filename() for attachment in mail.attachments} == {
        "witz-des-tages-logo.png",
        "witz-des-tages-illustration.jpg",
    }


def test_recipient_emails_narrow_the_audience(mailoutbox):
    active = seed.active_reciever()["email"]

    result = send_newsletter(
        {"joke_id": latest_joke().id},
        recipient_emails=[active, seed.pending_reciever()["email"]],
    )

    assert result["subscriber_count"] == 1
    assert [mail.to for mail in mailoutbox] == [[active]]


def test_the_newsletter_goes_out_once_per_joke_of_the_day(mailoutbox):
    send_newsletter({"joke_id": latest_joke().id})
    sent = len(mailoutbox)

    result = send_newsletter({"joke_id": latest_joke().id})

    assert result["status"] == "Newsletter already sent"
    assert len(mailoutbox) == sent
    assert get_latest_joke_of_the_day().newsletter_sent_at is not None


def test_a_test_send_to_specific_recievers_does_not_count_as_sent(mailoutbox):
    send_newsletter(
        {"joke_id": latest_joke().id},
        recipient_emails=[seed.active_reciever()["email"]],
    )

    assert get_latest_joke_of_the_day().newsletter_sent_at is None


def test_a_failed_dispatch_can_be_sent_again():
    with patch(
        "joke_newsletter.tasks.dispatch_newsletter", side_effect=OSError("redis down")
    ):
        with pytest.raises(OSError):
            send_newsletter({"joke_id": latest_joke().id})

    assert get_latest_joke_of_the_day().newsletter_sent_at is None


def test_a_joke_without_picture_cannot_be_sent():
    joke = JokeFactory()

    with pytest.raises(ValueError):
        send_newsletter({"joke_id": joke.id})


def test_unconfirmed_recievers_expire_after_a_day():
    stale = NewsletterRecieverFactory()
    fresh = NewsletterRecieverFactory()
    confirmed = NewsletterRecieverFactory(is_active=True)
    NewsletterReciever.objects.filter(pk__in=[stale.pk, confirmed.pk]).update(
        subscribed_at=timezone.now() - timedelta(hours=25)
    )

    delete_inactive_newsletter_recipients()

    remaining = set(NewsletterReciever.objects.values_list("pk", flat=True))
    assert stale.pk not in remaining
    assert {fresh.pk, confirmed.pk} <= remaining
