from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import ImageField

from jokes.models import Joke, ShareableImage, discard_image_file
from jokes.sharableImage.screenshot import ScreenshotFailed, capture_screenshot
from jokes.sharableImage.template import (
    FEED_SIZE,
    STORY_SIZE,
    get_shareable_image_html_templates,
)


def render_shareable_images(joke: Joke, image_field: ImageField) -> tuple[bytes, bytes]:
    """
    Raises:
        ScreenshotFailed: If either render fails
    """
    feed_html, story_html = get_shareable_image_html_templates(
        joke=joke, image_field=image_field
    )
    image_data = capture_screenshot(feed_html, FEED_SIZE)
    story_data = capture_screenshot(story_html, STORY_SIZE)

    if not image_data or not story_data:
        raise ScreenshotFailed("screenshot failed, is the chrome service reachable?")

    return image_data, story_data


def save_shareable_image_to_model(
    joke: Joke, image_data: bytes, story_data: bytes | None = None
) -> ShareableImage:
    # only the extension survives, upload_to rebuilds the whole path
    files = {"image": ContentFile(image_data, name=f"shareable_{joke.id}.jpg")}
    if story_data:
        files["story_image"] = ContentFile(story_data, name=f"story_{joke.id}.jpg")

    with transaction.atomic():
        shareable_image, _ = ShareableImage.objects.get_or_create(joke=joke)
        previous_names = {
            field: getattr(shareable_image, field).name for field in files
        }

        try:
            for field, image_file in files.items():
                getattr(shareable_image, field).save(
                    image_file.name, image_file, save=False
                )
            shareable_image.save()
        except Exception:
            # the files reach storage before the row is written, so a rollback
            # would leave them behind
            for field, previous_name in previous_names.items():
                name = getattr(shareable_image, field).name
                if name != previous_name:
                    discard_image_file(name, with_variants=False)
            raise

    return shareable_image
