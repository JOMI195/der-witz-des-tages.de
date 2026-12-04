import os
import smtplib
from copy import copy
from datetime import date, timedelta

from celery import group
from celery.exceptions import SoftTimeLimitExceeded
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import get_object_or_404
from django.utils import timezone

from appEmail.tasks import send_django_mail_with_logo
from config.celery import celery
from jokes.joke_of_the_day.joke_of_the_day import joke_of_the_day_from
from jokes.joke_picture.variants import email_variant_path
from jokes.models import Joke, JokeOfTheDay, JokePicture

from .models import NewsletterReciever


@celery.task(
    bind=True,
    max_retries=3,
    soft_time_limit=30,
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=60,
)
def send_single_email(self, template_name, context, from_email, to_email, images):
    try:
        send_django_mail_with_logo(
            template_name=template_name,
            context=context,
            from_email=from_email,
            to_emails=[to_email],
            images=images,
        )
    except SoftTimeLimitExceeded:
        self.retry(countdown=10)


def claim_newsletter(joke_of_the_day: JokeOfTheDay) -> bool:
    """Marks the newsletter as sent up front, so a rerun cannot send it twice."""
    return bool(
        JokeOfTheDay.objects.filter(
            pk=joke_of_the_day.pk, newsletter_sent_at__isnull=True
        ).update(newsletter_sent_at=timezone.now())
    )


@celery.task
def send_newsletter(joke_data, recipient_emails=None, batch_delay=5):
    joke = get_object_or_404(Joke, pk=joke_data["joke_id"])

    try:
        joke_picture: JokePicture = joke.joke_picture
    except ObjectDoesNotExist:
        raise ValueError("Selected joke does not have an associated picture.") from None

    claimed = None
    if not recipient_emails:
        joke_of_the_day = joke_of_the_day_from(joke_data)
        if joke_of_the_day is not None:
            if not claim_newsletter(joke_of_the_day):
                return {"status": "Newsletter already sent", "subscriber_count": 0}
            claimed = joke_of_the_day

    try:
        return dispatch_newsletter(joke, joke_picture, recipient_emails, batch_delay)
    except Exception:
        if claimed is not None:
            JokeOfTheDay.objects.filter(pk=claimed.pk).update(newsletter_sent_at=None)
        raise


def dispatch_newsletter(joke, joke_picture, recipient_emails, batch_delay):
    context = {
        "joke": joke.text,
        "date": date.today(),
        "username": (
            "Jomi" if joke.created_by.username == "admin" else joke.created_by.username
        ),
        "subject": "Dein Flach-/ Wortwitz des Tages",
    }

    if recipient_emails:
        subscribers = list(
            NewsletterReciever.objects.filter(
                email__in=recipient_emails, is_active=True
            )
        )
    else:
        subscribers = list(NewsletterReciever.objects.filter(is_active=True))

    subscriber_count = len(subscribers)

    batch_size = 10
    subscriber_batches = [
        subscribers[i : i + batch_size] for i in range(0, len(subscribers), batch_size)
    ]

    tasks = []
    for i, subscriber_batch in enumerate(subscriber_batches):
        email_tasks = []
        for subscriber in subscriber_batch:
            unsubscribe_link = os.environ.get(
                "FRONTEND_BASE_URL"
            ) + settings.FRONTEND_NEWSLETTER_RECIEVER_UNSUBSCRIBE_URL.format(
                unsubscribe_token=subscriber.unsubscribe_token
            )
            new_context = copy(context)
            new_context["unsubscribe_link"] = unsubscribe_link

            email_tasks.append(
                send_single_email.s(
                    template_name="joke_newsletter/joke_newsletter.html",
                    context=new_context,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to_email=subscriber.email,
                    images=[
                        {
                            # 800px JPEG instead of the full size original: the
                            # image is attached once per recipient
                            "path": email_variant_path(joke_picture.image),
                            "cid": "joke_image",
                            "template_identifier": "joke_image_cid",
                            "filename": "witz-des-tages-illustration.jpg",
                        }
                    ],
                )
            )

        batch_task = group(email_tasks)
        tasks.append(batch_task.apply_async(countdown=i * batch_delay))

    return {
        "status": "Newsletter sending initiated",
        "subscriber_count": subscriber_count,
    }


@celery.task
def delete_inactive_newsletter_recipients():
    """Delete newsletter recipients who haven't activated their account within 24 hours."""
    time_threshold = timezone.now() - timedelta(hours=24)
    inactive_recipients = NewsletterReciever.objects.filter(
        is_active=False, subscribed_at__lt=time_threshold
    )
    count = inactive_recipients.count()
    inactive_recipients.delete()
    return f"Deleted {count} inactive newsletter recipients."
