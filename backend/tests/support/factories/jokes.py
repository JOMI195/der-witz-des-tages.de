import factory
from django.core.files.base import ContentFile

from jokes.models import Joke, JokeOfTheDay, JokePicture, ShareableImage, SubmittedJoke
from tests.support.helpers.images import image_bytes

from .users import UserFactory


class JokeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Joke

    text = factory.Sequence(lambda n: f"Factory Witz Nummer {n}: {'ha' * (n % 7 + 1)}")
    created_by = factory.SubFactory(UserFactory)


class JokeOfTheDayFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = JokeOfTheDay

    joke = factory.SubFactory(JokeFactory)


class JokePictureFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = JokePicture

    joke = factory.SubFactory(JokeFactory)
    image = factory.LazyFunction(lambda: ContentFile(image_bytes(), name="joke.jpg"))


class ShareableImageFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = ShareableImage

    joke = factory.SubFactory(JokeFactory)
    image = factory.LazyFunction(
        lambda: ContentFile(image_bytes(size=(54, 54)), name="shareable.jpg")
    )


class SubmittedJokeFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = SubmittedJoke

    text = factory.Sequence(lambda n: f"Eingereichter Witz {n}")
    created_by = factory.SubFactory(UserFactory)
