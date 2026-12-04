import logging
import os
import random
from zoneinfo import ZoneInfo

from django.utils import timezone
from instagrapi import Client
from instagrapi.exceptions import LoginRequired

from jokes.joke_of_the_day.joke_of_the_day import get_latest_joke_of_the_day
from jokes.models import JokeOfTheDay, ShareableImage
from socials_sharing.cooldown import start_cooldown_after
from socials_sharing.instagram.session import InstagramSessionHandler
from socials_sharing.models import InstagramShare

logger = logging.getLogger(__name__)

CORE_HASHTAGS = ["#witzdestages", "#derwitzdestages"]
HASHTAG_POOL = [
    "#flachwitze",
    "#flachwitz",
    "#witze",
    "#bestewitze",
    "#witzegalerie",
    "#lustigewitze",
    "#deutschewitze",
    "#witzearmy",
    "#humor",
    "#lustig",
    "#lachen",
    "#jokes",
    "#comedy",
    "#memes",
    "#funny",
]
HASHTAG_SAMPLE_SIZE = (5, 9)

CAPTION_INTROS = [
    "Der Witz des Tages vom {day} 😂",
    "Unser Witz des Tages vom {day} 🤣",
    "{day}: Der Witz des Tages 😅",
    "Witz des Tages, {day} 😄",
    "Frisch aus dem Witzearchiv: der Witz des Tages vom {day} 😆",
]
CAPTION_BODIES = [
    "Besuche auch unsere Website www.der-witz-des-tages.de (Link in der Bio) für weitere tolle Features ✨:\n\n"
    "👥 Reiche deinen Lieblingswitz ein und zeige der Welt wie lustig du bist!\n"
    "📬 Abonniere unseren Email-Newsletter um tägliche Witze direkt in dein Postfach zu erhalten!",
    "Mehr Witze, selbst einen einreichen oder jeden Tag einen per Mail? "
    "Alles auf www.der-witz-des-tages.de (Link in der Bio) ✨",
    "👉 Noch mehr Witze findest du auf www.der-witz-des-tages.de (Link in der Bio).\n"
    "Dort kannst du auch deinen eigenen Witz einreichen 👥 und den Newsletter abonnieren 📬",
]
ACCESSIBILITY_TEXTS = [
    "An image featuring the joke of the day from the date {day}. "
    "The joke of the day is: {joke} and is printed on the bottom of the image. "
    "In the center is an illustration that highlights the joke of the day. "
    "Visit www.der-witz-des-tages.de for more jokes and information!",
    "Illustration for the joke of the day from {day}, with the joke printed "
    "below it on a colored card: {joke}",
]

CAPTION_MAX_LENGTH = 2200
GERMAN_TIMEZONE = "Europe/Berlin"


def apply_german_device(client: Client) -> None:
    """instagrapi poses as a US phone by default, which does not fit a German account."""
    client.set_locale("de_DE")
    client.set_country_code(49)
    offset = timezone.localtime(timezone=ZoneInfo(GERMAN_TIMEZONE)).utcoffset()
    client.set_timezone_offset(int(offset.total_seconds()), GERMAN_TIMEZONE)


def new_client() -> Client:
    client = Client()
    client.delay_range = [1, 3]
    apply_german_device(client)
    return client


def login_user_to_instagram() -> Client:
    """
    Login to Instagram, preferring the cached session over the credentials.

    Returns:
        Client: Authenticated Instagram client instance

    Raises:
        Exception: If login fails with both session and credentials
    """
    username = os.environ.get("INSTAGRAM_USERNAME")
    password = os.environ.get("INSTAGRAM_PASSWORD")

    if not username or not password:
        raise Exception("Instagram credentials not configured")

    client = new_client()

    session = InstagramSessionHandler.get_cached_session()

    if session:
        try:
            client.set_settings(session)
            apply_german_device(client)
            client.login(username, password)
            client.get_timeline_feed()
            logger.info("Logged in to Instagram via cached session")
            InstagramSessionHandler.save_cached_session(client.get_settings())
            return client
        except LoginRequired:
            logger.info("Cached Instagram session expired, logging in with credentials")
            # Keep the device fingerprint, Instagram distrusts a new one.
            uuids = client.get_settings()["uuids"]
            client.set_settings({})
            client.set_uuids(uuids)
            apply_german_device(client)
        except Exception as e:
            logger.warning("Login via cached Instagram session failed: %s", e)
            client = new_client()

    client.login(username, password)
    client.get_timeline_feed()
    logger.info("Logged in to Instagram as %s via credentials", username)
    InstagramSessionHandler.save_cached_session(client.get_settings())

    return client


def joke_of_the_day_date(joke_of_the_day: JokeOfTheDay) -> str:
    """The day the joke was picked for, which is not today for a backfilled post."""
    return timezone.localtime(joke_of_the_day.created_at).strftime("%d.%m.%Y")


def build_hashtags(rng: random.Random) -> str:
    sampled = rng.sample(HASHTAG_POOL, rng.randint(*HASHTAG_SAMPLE_SIZE))
    hashtags = CORE_HASHTAGS + sampled
    rng.shuffle(hashtags)
    return " ".join(hashtags)


def build_caption(day: str, rng: random.Random | None = None) -> str:
    """Worded differently every time, an identical caption each day reads as a bot."""
    rng = rng or random.Random()
    caption = "\n\n".join(
        [
            rng.choice(CAPTION_INTROS).format(day=day),
            rng.choice(CAPTION_BODIES),
            build_hashtags(rng),
        ]
    )

    if len(caption) > CAPTION_MAX_LENGTH:
        raise ValueError(
            f"Caption exceeds Instagram's {CAPTION_MAX_LENGTH} character limit"
        )

    return caption


def build_accessibility_text(
    joke_text: str, day: str, rng: random.Random | None = None
) -> str:
    rng = rng or random.Random()
    return rng.choice(ACCESSIBILITY_TEXTS).format(day=day, joke=joke_text)


def get_shareable_file(joke_of_the_day: JokeOfTheDay, field: str = "image") -> str:
    """
    Raises:
        Exception: If the joke has no such image or the file is gone
    """
    shareable_image: ShareableImage = getattr(
        joke_of_the_day.joke, "shareable_image", None
    )
    image = getattr(shareable_image, field, None)
    if not image:
        raise Exception(f"Joke of the day {joke_of_the_day.pk} has no {field}")

    if not os.path.exists(image.path):
        raise Exception(
            f"{field} file for joke of the day {joke_of_the_day.pk} is missing: "
            f"{image.name}"
        )

    return image.path


def upload_to_feed(
    client: Client, joke_of_the_day: JokeOfTheDay, is_backfill: bool = False
):
    """
    Uploads the shareable image to the feed and records it in the ledger.

    Raises:
        Exception: If the upload fails or Instagram returns no media
    """
    path = get_shareable_file(joke_of_the_day)
    day = joke_of_the_day_date(joke_of_the_day)

    media = client.photo_upload(
        path=path,
        caption=build_caption(day),
        extra_data={
            "custom_accessibility_caption": build_accessibility_text(
                joke_of_the_day.joke.text, day
            )
        },
    )

    if not getattr(media, "pk", None):
        raise Exception("Upload to feed returned no media object")

    InstagramShare.objects.create(
        joke=joke_of_the_day.joke,
        kind=InstagramShare.FEED,
        media_pk=str(media.pk),
        is_backfill=is_backfill,
    )
    logger.info("Uploaded joke %s to feed (%s)", joke_of_the_day.joke_id, media.pk)

    return media


def upload_to_story(client: Client, joke_of_the_day: JokeOfTheDay):
    """
    Uploads the shareable image as a story and records it in the ledger.

    Raises:
        Exception: If the upload fails or Instagram returns no media
    """
    path = get_shareable_file(joke_of_the_day, "story_image")
    day = joke_of_the_day_date(joke_of_the_day)

    media = client.photo_upload_to_story(
        path=path,
        extra_data={
            "custom_accessibility_caption": build_accessibility_text(
                joke_of_the_day.joke.text, day
            )
        },
    )

    if not getattr(media, "pk", None):
        raise Exception("Upload to story returned no media object")

    InstagramShare.objects.update_or_create(
        joke=joke_of_the_day.joke,
        kind=InstagramShare.STORY,
        defaults={"media_pk": str(media.pk)},
    )
    logger.info("Uploaded joke %s to story (%s)", joke_of_the_day.joke_id, media.pk)

    return media


def pending_kinds(
    joke_of_the_day: JokeOfTheDay, kinds: list[str] | None = None
) -> list[str]:
    shared = set(
        InstagramShare.objects.filter(joke=joke_of_the_day.joke).values_list(
            "kind", flat=True
        )
    )
    return [
        kind
        for kind in (InstagramShare.FEED, InstagramShare.STORY)
        if kind not in shared and (kinds is None or kind in kinds)
    ]


def upload_shareable_image(
    client: Client,
    joke_of_the_day: JokeOfTheDay | None = None,
    kinds: list[str] | None = None,
) -> None:
    """
    Shares the joke of the day on Instagram, skipping whatever the ledger already
    has so a rerun never posts twice. Stops at the first failure, a second request
    right after a rejected one only makes Instagram more suspicious.

    Raises:
        Exception: If there is nothing to share or an upload fails
    """
    joke_of_the_day = joke_of_the_day or get_latest_joke_of_the_day()
    if joke_of_the_day is None:
        raise Exception("No joke of the day exists, nothing to share")

    uploads = {
        InstagramShare.FEED: upload_to_feed,
        InstagramShare.STORY: upload_to_story,
    }

    for kind in pending_kinds(joke_of_the_day, kinds):
        uploads[kind](client, joke_of_the_day)


def share_on_instagramm(
    joke_of_the_day: JokeOfTheDay | None = None, kinds: list[str] | None = None
) -> None:
    """
    Raises:
        Exception: If login or upload fails, after pausing all automated posting
    """
    joke_of_the_day = joke_of_the_day or get_latest_joke_of_the_day()
    if joke_of_the_day is not None and not pending_kinds(joke_of_the_day, kinds):
        logger.info("Joke %s is already on Instagram", joke_of_the_day.joke_id)
        return

    try:
        client = login_user_to_instagram()
        upload_shareable_image(client, joke_of_the_day, kinds)
    except Exception as e:
        logger.exception("Sharing joke of the day on Instagram failed")
        start_cooldown_after(e)
        raise
