from random import choice

import openai
import requests
from django.core.exceptions import ObjectDoesNotExist

from config.celery import celery
from jokes.joke_of_the_day.joke_of_the_day import (
    create_joke_of_the_day_entry,
    get_joke_of_the_day,
    get_todays_joke_of_the_day,
    joke_data_for,
    joke_of_the_day_from,
)
from jokes.joke_of_the_day.media import has_picture
from jokes.joke_picture.image import TransientImageGenerationError
from jokes.joke_picture.joke_picture import get_or_create_joke_picture
from jokes.models import Joke
from jokes.sharableImage.screenshot import ScreenshotFailed, capture_screenshot
from jokes.sharableImage.sharableImage import save_shareable_image_to_model
from jokes.sharableImage.template import get_shareable_image_html_template


@celery.task(
    autoretry_for=(
        TransientImageGenerationError,
        requests.ConnectionError,
        requests.Timeout,
        openai.APIConnectionError,
        openai.RateLimitError,
        openai.InternalServerError,
    ),
    max_retries=6,
    retry_backoff=120,
    retry_backoff_max=1800,
    retry_jitter=False,
)
def create_joke_picture(joke_data) -> dict[str, int]:
    joke = Joke.objects.get(id=joke_data["joke_id"])
    if not has_picture(joke):
        get_or_create_joke_picture(joke=joke)
    return joke_data


@celery.task
def select_joke_of_the_day() -> dict[str, int]:
    joke_of_the_day = get_todays_joke_of_the_day()
    if joke_of_the_day is None:
        joke_of_the_day = create_joke_of_the_day_entry(get_joke_of_the_day())
    return joke_data_for(joke_of_the_day)


@celery.task
def get_allready_created_joke_of_the_day() -> dict[str, int]:
    jokes_with_pictures = Joke.objects.filter(joke_picture__isnull=False)

    if not jokes_with_pictures.exists():
        raise ValueError("No jokes with pictures available.")

    random_joke = choice(jokes_with_pictures)

    try:
        _ = random_joke.joke_picture
    except ObjectDoesNotExist:
        raise ValueError("Selected joke does not have an associated picture.") from None

    return {"joke_id": random_joke.id}


@celery.task(
    autoretry_for=(ScreenshotFailed,),
    max_retries=5,
    retry_backoff=60,
    retry_backoff_max=600,
    retry_jitter=False,
)
def create_shareable_image(joke_data=None, *args, **kwargs):
    joke_of_the_day = joke_of_the_day_from(joke_data)
    if joke_of_the_day is None:
        raise ValueError("No joke of the day exists, nothing to render.")

    joke = joke_of_the_day.joke
    html_content = get_shareable_image_html_template(
        joke=joke, image_field=joke.joke_picture.image
    )

    image_data = capture_screenshot(html_content)
    if not image_data:
        raise ScreenshotFailed("screenshot failed, is the chrome service reachable?")

    save_shareable_image_to_model(joke=joke, image_data=image_data)

    return joke_data_for(joke_of_the_day)
