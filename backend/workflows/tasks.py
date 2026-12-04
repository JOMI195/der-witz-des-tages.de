from celery import chain, group

from config.celery import celery
from joke_newsletter.tasks import send_newsletter
from jokes.joke_of_the_day.joke_of_the_day import (
    get_todays_joke_of_the_day,
    joke_data_for,
    joke_of_the_day_from,
)
from jokes.joke_of_the_day.media import has_picture, has_shareable_image
from jokes.models import JokeOfTheDay
from jokes.tasks import (
    create_joke_picture,
    create_shareable_image,
    get_allready_created_joke_of_the_day,
    select_joke_of_the_day,
)
from seo.tasks import render_seo_pages
from socials_sharing.tasks import share_on_socials

PICTURE = "picture"
NEWSLETTER = "newsletter"
SHAREABLE_IMAGE = "shareable_image"


def missing_steps(joke_of_the_day: JokeOfTheDay) -> list[str]:
    """
    Instagram is not tracked here: it only runs behind a fresh shareable image,
    a failed post is left to the backfill instead of hammering the login.
    """
    joke = joke_of_the_day.joke
    steps = []
    if not has_picture(joke):
        steps.append(PICTURE)
    if joke_of_the_day.newsletter_sent_at is None:
        steps.append(NEWSLETTER)
    if not has_shareable_image(joke):
        steps.append(SHAREABLE_IMAGE)
    return steps


def build_canvas(joke_data: dict, steps: list[str]):
    after_picture = []
    if NEWSLETTER in steps:
        after_picture.append(send_newsletter.si(joke_data))
    if SHAREABLE_IMAGE in steps:
        after_picture.append(
            chain(
                create_shareable_image.si(joke_data),
                group(render_seo_pages.s(), share_on_socials.s()),
            )
        )

    branches = group(after_picture) if after_picture else None

    if PICTURE not in steps:
        return branches

    picture = create_joke_picture.si(joke_data)
    return chain(picture, branches) if branches else picture


@celery.task
def dispatch_missing_steps(joke_data) -> dict:
    joke_of_the_day = joke_of_the_day_from(joke_data)
    joke_data = joke_data_for(joke_of_the_day)
    steps = missing_steps(joke_of_the_day)

    canvas = build_canvas(joke_data, steps)
    if canvas is not None:
        canvas.apply_async()

    return {**joke_data, "dispatched": steps}


@celery.task
def joke_of_the_day_full_workflow():
    chain(select_joke_of_the_day.s(), dispatch_missing_steps.s()).apply_async()


@celery.task
def catch_up_joke_of_the_day():
    joke_of_the_day = get_todays_joke_of_the_day()
    if joke_of_the_day is None:
        joke_of_the_day_full_workflow.delay()
        return {"dispatched": "full workflow"}

    return dispatch_missing_steps(joke_data_for(joke_of_the_day))


@celery.task
def joke_of_the_day_full_workflow_specific(recipient_emails):
    chain(
        select_joke_of_the_day.s(),
        create_joke_picture.s(),
        send_newsletter.s(recipient_emails=recipient_emails),
    ).apply_async()


@celery.task
def joke_of_the_day_email_only_workflow_specific(recipient_emails):
    chain(
        get_allready_created_joke_of_the_day.s(),
        send_newsletter.s(recipient_emails=recipient_emails),
    ).apply_async()
