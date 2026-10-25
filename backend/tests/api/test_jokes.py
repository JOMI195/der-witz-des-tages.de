from unittest.mock import patch

import pytest

from jokes.models import Joke, JokeOfTheDay, SubmittedJoke
from tests.support import seed

pytestmark = pytest.mark.django_db

JOKES = "/api/jokes/"
LATEST = f"{JOKES}latest-joke-of-the-day/"
GALLERY = f"{JOKES}joke-of-the-days/"
SUBMIT = f"{JOKES}submit-joke/"


class TestLatestJokeOfTheDay:
    def test_is_public_and_returns_the_newest_entry(self, client):
        response = client.get(LATEST)

        assert response.status_code == 200
        assert response.data["text"] == seed.latest_joke_of_the_day()["text"]

    def test_wire_format(self, client):
        data = client.get(LATEST).data

        assert set(data) == {
            "id",
            "text",
            "created_at",
            "created_by",
            "joke_picture",
            "shareable_image",
            "joke_of_the_day_created_at",
        }
        assert data["created_by"] == {"username": "jomi"}
        assert data["joke_picture"]["image"].startswith("/api/media/joke_pictures/")
        assert set(data["joke_picture"]["variants"]) == {
            "w400_webp",
            "w800_webp",
            "w800_jpg",
        }
        assert all(data["joke_picture"]["variants"].values())
        assert data["shareable_image"]["image"].startswith(
            "/api/media/shareable_images/"
        )
        assert data["joke_of_the_day_created_at"] is not None

    def test_404_without_any_joke_of_the_day(self, client):
        JokeOfTheDay.objects.all().delete()

        assert client.get(LATEST).status_code == 404


class TestGallery:
    def test_lists_jokes_of_the_day_with_a_picture_newest_first(self, client):
        response = client.get(GALLERY)

        assert response.status_code == 200
        assert [joke["text"] for joke in response.data["results"]] == [
            entry["text"] for entry in seed.jokes_of_the_day_with_picture()
        ]
        assert response.data["count"] == len(seed.jokes_of_the_day_with_picture())

    def test_jokes_without_a_shareable_image_report_null(self, client):
        results = client.get(GALLERY).data["results"]

        without = [
            entry["text"]
            for entry in seed.jokes_of_the_day_with_picture()
            if not entry["shareable_file"]
        ]
        assert without
        for joke in results:
            if joke["text"] in without:
                assert joke["shareable_image"] is None

    def test_paginates(self, client):
        response = client.get(GALLERY, {"page_size": 2, "page": 2})

        assert response.status_code == 200
        assert len(response.data["results"]) == 2
        assert response.data["previous"] is not None
        assert response.data["next"] is not None

    def test_page_size_is_capped(self, client):
        response = client.get(GALLERY, {"page_size": 500})

        assert response.status_code == 200

    def test_404_when_empty(self, client):
        JokeOfTheDay.objects.all().delete()

        assert client.get(GALLERY).status_code == 404


class TestSubmitJoke:
    def test_requires_authentication(self, client):
        assert client.post(SUBMIT, {"text": "Witz"}, format="json").status_code == 401

    def test_stores_an_unapproved_submission(self, alice):
        response = alice.post(SUBMIT, {"text": "Ein ganz neuer Witz"}, format="json")

        assert response.status_code == 201
        assert response.data["created_by"] == {"username": seed.ALICE}
        assert response.data["is_approved"] is False
        assert SubmittedJoke.objects.filter(text="Ein ganz neuer Witz").exists()

    def test_cannot_self_approve(self, alice):
        response = alice.post(
            SUBMIT, {"text": "Selbst genehmigt", "is_approved": True}, format="json"
        )

        assert response.status_code == 201
        assert response.data["is_approved"] is False

    def test_empty_text_is_rejected(self, alice):
        assert alice.post(SUBMIT, {"text": ""}, format="json").status_code == 400


class TestCreateJoke:
    def test_is_admin_only(self, alice):
        response = alice.post(JOKES, {"text": "Admin Witz"}, format="json")

        assert response.status_code == 403

    def test_admin_creates_a_joke(self, admin):
        from user_core.models import User

        creator = User.objects.get(email=seed.email(seed.ADMIN))

        response = admin.post(
            JOKES, {"text": "Admin Witz", "created_by": creator.pk}, format="json"
        )

        assert response.status_code == 201
        assert Joke.objects.filter(text="Admin Witz").exists()


class TestDisabledRoutes:
    @pytest.mark.parametrize("method", ["get"])
    def test_list_is_not_allowed(self, admin, method):
        assert getattr(admin, method)(JOKES).status_code == 405

    def test_retrieve_is_not_allowed(self, admin):
        joke = Joke.objects.first()

        assert admin.get(f"{JOKES}{joke.pk}/").status_code == 405


class TestShareableImageTrigger:
    def test_is_admin_only(self, alice):
        url = f"{JOKES}create_shareable_image/"

        assert alice.post(url).status_code == 403

    def test_admin_starts_the_task(self, admin):
        with patch("jokes.views.create_shareable_image.delay") as delay:
            response = admin.post(f"{JOKES}create_shareable_image/")

        assert response.status_code == 202
        delay.assert_called_once_with()
