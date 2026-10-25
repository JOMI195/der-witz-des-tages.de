from datetime import timedelta

import pytest
from django.utils import timezone

from joke_newsletter.models import NewsletterReciever
from joke_newsletter.tasks import delete_inactive_newsletter_recipients, send_newsletter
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
