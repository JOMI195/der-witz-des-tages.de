import os

from jokes.models import Joke, JokePicture, ShareableImage


def file_exists(instance) -> bool:
    return bool(instance.image.name) and os.path.isfile(instance.image.path)


def has_picture(joke: Joke) -> bool:
    picture = JokePicture.objects.filter(joke=joke).first()
    return picture is not None and file_exists(picture)


def has_shareable_image(joke: Joke) -> bool:
    shareable_image = ShareableImage.objects.filter(joke=joke).first()
    return shareable_image is not None and file_exists(shareable_image)
