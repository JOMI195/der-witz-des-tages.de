import factory

from joke_newsletter.models import NewsletterReciever


class NewsletterRecieverFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = NewsletterReciever

    email = factory.Sequence(lambda n: f"factory.reciever{n}@der-witz-des-tages.local")
    is_active = False
