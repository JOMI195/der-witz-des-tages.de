import json
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from joke_newsletter.models import NewsletterReciever
from jokes.joke_picture.joke_picture import save_image_to_model
from jokes.models import Joke, JokeOfTheDay, JokePicture, ShareableImage
from jokes.sharableImage.sharableImage import save_shareable_image_to_model
from user_core.models import User


class Command(BaseCommand):
    help = (
        "Seed deterministic users, jokes, jokes of the day and newsletter "
        "recievers for dev/local environments. Idempotent."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--allow-production",
            action="store_true",
            help="Allow running seeding while PRODUCTION=True.",
        )

    def handle(self, *args, **options):
        if settings.PRODUCTION and not options["allow_production"]:
            raise CommandError(
                "Refusing to seed while PRODUCTION=True. "
                "Use --allow-production only when you explicitly intend this."
            )

        users = self._ensure_users(self._load("users.json"))
        jokes = self._ensure_jokes(self._load("jokes.json"), users)
        self._ensure_jokes_of_the_day(self._load("jokes-of-the-day.json"), jokes)
        self._ensure_newsletter_recievers(self._load("newsletter-recievers.json"))

        self.stdout.write(self.style.SUCCESS("Seeded dev/local data."))

    @property
    def _seed_data_dir(self) -> Path:
        return Path(settings.SEED_DATA_DIR)

    def _load(self, file_name):
        path = self._seed_data_dir / file_name
        if not path.exists():
            raise CommandError(f"Seed data file not found: {path}")
        return json.loads(path.read_text(encoding="utf-8"))

    def _asset(self, folder, file_name) -> bytes:
        path = self._seed_data_dir / "assets" / folder / file_name
        if not path.exists():
            raise CommandError(f"Seed asset not found: {path}")
        return path.read_bytes()

    def _ensure_users(self, entries):
        users = {}
        for entry in entries:
            user = User.objects.filter(email=entry["email"]).first()
            if user is None:
                user = User.objects.create_user(
                    email=entry["email"],
                    username=entry["username"],
                    password=entry["password"],
                    is_active=True,
                    is_staff=entry["is_staff"],
                    is_superuser=entry["is_staff"],
                    is_admin=entry["is_staff"],
                )
            if user.account.recieves_newsletter != entry["recieves_newsletter"]:
                user.account.recieves_newsletter = entry["recieves_newsletter"]
                user.account.save()
            users[entry["username"]] = user
        return users

    def _ensure_jokes(self, entries, users):
        jokes = {}
        for entry in entries:
            joke, _ = Joke.objects.get_or_create(
                text=entry["text"],
                defaults={
                    "created_by": users[entry["created_by"]],
                    "joke_of_the_day_selection_weight": entry["weight"],
                },
            )
            jokes[entry["text"]] = joke
        return jokes

    def _ensure_jokes_of_the_day(self, entries, jokes):
        for entry in entries:
            joke = jokes[entry["text"]]

            joke_of_the_day = JokeOfTheDay.objects.filter(joke=joke).first()
            if joke_of_the_day is None:
                joke_of_the_day = JokeOfTheDay.objects.create(joke=joke)
                JokeOfTheDay.objects.filter(pk=joke_of_the_day.pk).update(
                    created_at=timezone.now() - timedelta(days=entry["days_ago"])
                )

            if (
                entry["picture_file"]
                and not JokePicture.objects.filter(joke=joke).exists()
            ):
                save_image_to_model(
                    joke=joke,
                    image_data=self._asset("joke-pictures", entry["picture_file"]),
                )

            if (
                entry["shareable_file"]
                and not ShareableImage.objects.filter(joke=joke).exists()
            ):
                save_shareable_image_to_model(
                    joke=joke,
                    image_data=self._asset("shareable-images", entry["shareable_file"]),
                )

    def _ensure_newsletter_recievers(self, entries):
        for entry in entries:
            NewsletterReciever.objects.update_or_create(
                email=entry["email"],
                defaults={
                    "is_active": entry["is_active"],
                    "activation_token": entry["activation_token"],
                    "unsubscribe_token": entry["unsubscribe_token"],
                },
            )
