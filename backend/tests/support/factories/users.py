import factory

from user_core.models import User

FACTORY_PASSWORD = "factory-pass1"


class UserFactory(factory.django.DjangoModelFactory):
    """Goes through create_user, so the Account and its signals exist like in production."""

    class Meta:
        model = User

    email = factory.Sequence(lambda n: f"factory.user{n}@der-witz-des-tages.local")
    username = factory.Sequence(lambda n: f"factory_user_{n}")
    password = FACTORY_PASSWORD
    is_active = True

    @classmethod
    def _create(cls, model_class, *args, **kwargs):
        return model_class.objects.create_user(*args, **kwargs)
