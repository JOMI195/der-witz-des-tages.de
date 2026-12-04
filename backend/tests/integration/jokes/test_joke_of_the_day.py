from datetime import timedelta
from unittest.mock import MagicMock, patch

import pytest
from celery.exceptions import Retry
from django.db.models import F

from jokes.joke_of_the_day.joke_of_the_day import (
    get_joke_of_the_day,
    get_latest_joke_of_the_day,
)
from jokes.joke_picture.image import (
    ImageGenerationError,
    TransientImageGenerationError,
    generate_image_content,
)
from jokes.joke_picture.joke_picture import save_image_to_model
from jokes.joke_picture.prompt import generateJokePicturePrompt
from jokes.models import Joke, JokeOfTheDay, JokePicture, SubmittedJoke
from jokes.submissions import approve_submissions, find_conflicts
from jokes.tasks import (
    create_joke_picture,
    create_shareable_image,
    get_allready_created_joke_of_the_day,
    select_joke_of_the_day,
)
from tests.support import seed
from tests.support.factories import JokeFactory, SubmittedJokeFactory
from tests.support.helpers.images import image_bytes

pytestmark = pytest.mark.django_db


class TestSelection:
    def test_prefers_jokes_that_were_never_picked(self):
        used = set(JokeOfTheDay.objects.values_list("joke_id", flat=True))

        for _ in range(20):
            assert get_joke_of_the_day().id not in used

    def test_falls_back_to_all_jokes_once_every_joke_was_picked(self):
        for joke in Joke.objects.exclude(joke_of_the_day__isnull=False):
            JokeOfTheDay.objects.create(joke=joke)

        assert get_joke_of_the_day() in Joke.objects.all()

    def test_raises_without_any_joke(self):
        JokeOfTheDay.objects.all().delete()
        Joke.objects.all().delete()

        with pytest.raises(ValueError):
            get_joke_of_the_day()

    def test_weight_decides(self):
        unused = Joke.objects.exclude(joke_of_the_day__isnull=False)
        favourite = unused.first()
        unused.exclude(pk=favourite.pk).update(joke_of_the_day_selection_weight=1)
        Joke.objects.filter(pk=favourite.pk).update(
            joke_of_the_day_selection_weight=100
        )

        picks = [get_joke_of_the_day().pk for _ in range(50)]

        assert picks.count(favourite.pk) > 25

    def test_latest_is_the_newest_entry(self):
        assert (
            get_latest_joke_of_the_day().joke.text
            == seed.latest_joke_of_the_day()["text"]
        )

    def test_select_task_records_the_pick(self):
        JokeOfTheDay.objects.update(created_at=F("created_at") - timedelta(days=1))
        before = JokeOfTheDay.objects.count()

        result = select_joke_of_the_day()

        assert JokeOfTheDay.objects.count() == before + 1
        assert get_latest_joke_of_the_day().joke_id == result["joke_id"]

    def test_select_task_keeps_todays_pick(self):
        today = get_latest_joke_of_the_day()
        before = JokeOfTheDay.objects.count()

        result = select_joke_of_the_day()

        assert JokeOfTheDay.objects.count() == before
        assert result == {"joke_id": today.joke_id, "joke_of_the_day_id": today.pk}

    def test_already_created_task_returns_a_joke_with_picture(self):
        result = get_allready_created_joke_of_the_day()

        assert JokePicture.objects.filter(joke_id=result["joke_id"]).exists()

    def test_already_created_task_raises_without_pictures(self):
        JokePicture.objects.all().delete()

        with pytest.raises(ValueError):
            get_allready_created_joke_of_the_day()


class TestPictureGeneration:
    def test_prompt_asks_openai_about_the_joke(self):
        completion = MagicMock()
        completion.choices[0].message.content = "the representation shows a cat"

        with patch("jokes.joke_picture.prompt.OpenAI") as openai:
            openai.return_value.chat.completions.create.return_value = completion
            prompt = generateJokePicturePrompt("Was ist grün?")

        assert prompt == "the representation shows a cat"
        sent = openai.return_value.chat.completions.create.call_args.kwargs
        assert "Was ist grün?" in sent["messages"][0]["content"]

    def test_image_api_answer_is_decoded(self):
        import base64

        response = MagicMock(status_code=200)
        response.json.return_value = {"image": base64.b64encode(b"jpeg").decode()}

        with patch("jokes.joke_picture.image.requests.post", return_value=response):
            assert generate_image_content("a cat") == b"jpeg"

    def test_image_api_server_error_is_transient_and_explained(self):
        response = MagicMock(
            status_code=500, text="upstream down", headers={"request-id": "req-1"}
        )

        with patch("jokes.joke_picture.image.requests.post", return_value=response):
            with pytest.raises(TransientImageGenerationError) as raised:
                generate_image_content("a cat")

        assert "upstream down" in str(raised.value)
        assert "req-1" in str(raised.value)

    def test_image_api_client_error_is_not_transient(self):
        response = MagicMock(status_code=400, text="bad prompt", headers={})

        with patch("jokes.joke_picture.image.requests.post", return_value=response):
            with pytest.raises(ImageGenerationError) as raised:
                generate_image_content("a cat")

        assert not isinstance(raised.value, TransientImageGenerationError)

    def test_picture_task_retries_a_transient_error(self):
        joke = JokeFactory()

        with (
            patch(
                "jokes.joke_picture.joke_picture.generateJokePicturePrompt",
                return_value="prompt",
            ),
            patch(
                "jokes.joke_picture.joke_picture.generate_image_content",
                side_effect=TransientImageGenerationError("500"),
            ),
        ):
            with pytest.raises(Retry):
                create_joke_picture.delay({"joke_id": joke.id})

    def test_picture_task_keeps_an_existing_picture(self, media_root):
        joke = JokeFactory()
        save_image_to_model(joke=joke, image_data=image_bytes(size=(900, 900)))

        with patch(
            "jokes.joke_picture.joke_picture.generate_image_content"
        ) as image_api:
            create_joke_picture({"joke_id": joke.id})

        image_api.assert_not_called()

    def test_task_stores_the_picture_with_variants(self, media_root):
        joke = JokeFactory()

        with (
            patch(
                "jokes.joke_picture.joke_picture.generateJokePicturePrompt",
                return_value="prompt",
            ),
            patch(
                "jokes.joke_picture.joke_picture.generate_image_content",
                return_value=image_bytes(size=(900, 900)),
            ),
        ):
            result = create_joke_picture({"joke_id": joke.id})

        assert result == {"joke_id": joke.id}
        picture = JokePicture.objects.get(joke=joke)
        stored = list((media_root / picture.image.name).parent.iterdir())
        assert len(stored) == 4

    def test_shareable_image_task_renders_feed_and_story(self, media_root):
        with patch(
            "jokes.sharableImage.sharableImage.capture_screenshot",
            return_value=image_bytes(size=(54, 54)),
        ) as screenshot:
            create_shareable_image()

        latest = get_latest_joke_of_the_day().joke
        assert [call.args[1] for call in screenshot.call_args_list] == [
            (1080, 1080),
            (1080, 1920),
        ]
        assert all(latest.text in call.args[0] for call in screenshot.call_args_list)
        latest.shareable_image.refresh_from_db()
        assert (media_root / latest.shareable_image.image.name).exists()
        assert (media_root / latest.shareable_image.story_image.name).exists()

    def test_failed_screenshot_is_retried_instead_of_saved(self, media_root):
        latest = get_latest_joke_of_the_day()

        with patch(
            "jokes.sharableImage.sharableImage.capture_screenshot", return_value=None
        ):
            with pytest.raises(Retry):
                create_shareable_image.delay(
                    {"joke_id": latest.joke_id, "joke_of_the_day_id": latest.pk}
                )


class TestSubmittedJokes:
    def test_approving_creates_a_joke_and_removes_the_submission(self):
        submitted = SubmittedJokeFactory(text="Ein völlig neuer Witz über Kekse")

        approved, conflicts = approve_submissions([submitted])

        joke = Joke.objects.get(text="Ein völlig neuer Witz über Kekse")
        assert approved == [joke]
        assert conflicts == []
        assert joke.joke_of_the_day_selection_weight == 40
        assert not SubmittedJoke.objects.filter(pk=submitted.pk).exists()

    def test_near_duplicate_stays_open_while_the_rest_is_approved(self):
        existing = Joke.objects.get(text=seed.jokes()[0]["text"])
        duplicate = SubmittedJokeFactory(text=existing.text.upper() + "!")
        fresh = SubmittedJokeFactory(text="Ein völlig neuer Witz über Kekse")

        approved, conflicts = approve_submissions([duplicate, fresh])

        assert [joke.text for joke in approved] == [fresh.text]
        [(held_back, match)] = conflicts
        assert held_back == duplicate
        assert (match.pk, match.kind) == (existing.pk, "joke")
        assert match.score >= 80
        assert SubmittedJoke.objects.filter(pk=duplicate.pk).exists()

    def test_identical_submissions_in_one_batch_are_approved_once(self):
        first = SubmittedJokeFactory(text="Treffen sich zwei Kekse im Ofen.")
        second = SubmittedJokeFactory(text="treffen sich zwei kekse im ofen")

        approved, conflicts = approve_submissions([first, second])

        assert Joke.objects.filter(text=first.text).count() == 1
        [(held_back, match)] = conflicts
        assert held_back == second
        assert match.pk == approved[0].pk
        assert SubmittedJoke.objects.filter(pk=second.pk).exists()

    def test_find_conflicts_flags_jokes_and_newer_duplicate_submissions(self):
        existing = Joke.objects.get(text=seed.jokes()[0]["text"])
        like_joke = SubmittedJokeFactory(text=existing.text + "!")
        older = SubmittedJokeFactory(text="Treffen sich zwei Kekse im Ofen.")
        newer = SubmittedJokeFactory(text="Treffen sich zwei Kekse im Ofen!")
        SubmittedJoke.objects.filter(pk=newer.pk).update(
            created_at=older.created_at + timedelta(minutes=1)
        )

        conflicts = find_conflicts()

        assert conflicts[like_joke.pk].pk == existing.pk
        assert (conflicts[newer.pk].pk, conflicts[newer.pk].kind) == (
            older.pk,
            "submission",
        )
        assert older.pk not in conflicts
        assert set(find_conflicts([newer.pk])) == {newer.pk}
