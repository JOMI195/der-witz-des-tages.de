import pytest
from django.test import Client

from jokes.models import Joke, JokePicture
from tests.support import seed
from user_core.models import User

pytestmark = pytest.mark.django_db


def test_openapi_schema_generates():
    """The schema routes only exist with DEBUG, which pytest-django switches off."""
    from drf_spectacular.generators import SchemaGenerator

    schema = SchemaGenerator().get_schema(request=None, public=True)

    assert "/api/jokes/latest-joke-of-the-day/" in schema["paths"]
    assert "/api/auth/jwt/create/" in schema["paths"]


@pytest.fixture
def admin_site():
    browser = Client()
    browser.force_login(User.objects.get(email=seed.email(seed.ADMIN)))
    return browser


@pytest.mark.parametrize(
    "path",
    [
        "/api/admin/",
        "/api/admin/jokes/joke/",
        "/api/admin/jokes/jokepicture/",
        "/api/admin/jokes/shareableimage/",
        "/api/admin/jokes/jokeoftheday/",
        "/api/admin/jokes/submittedjoke/",
        "/api/admin/joke_newsletter/newsletterreciever/",
        "/api/admin/user_core/user/",
        "/api/admin/user_accounts/account/",
        "/api/admin/socials_sharing/instagramshare/",
        "/api/admin/django_celery_beat/periodictask/",
        "/api/admin/django_celery_results/taskresult/",
    ],
)
def test_admin_changelists_render(admin_site, path):
    assert admin_site.get(path).status_code == 200


def test_admin_change_pages_render_the_pictures(admin_site):
    joke = Joke.objects.filter(joke_picture__isnull=False).first()
    picture = JokePicture.objects.get(joke=joke)
    user = User.objects.get(email=seed.email(seed.ALICE))

    joke_page = admin_site.get(f"/api/admin/jokes/joke/{joke.pk}/change/")
    picture_page = admin_site.get(f"/api/admin/jokes/jokepicture/{picture.pk}/change/")
    user_page = admin_site.get(f"/api/admin/user_core/user/{user.pk}/change/")

    assert joke_page.status_code == 200
    assert picture.image.url.encode() in joke_page.content
    assert picture_page.status_code == 200
    assert user_page.status_code == 200


def test_admin_add_user_creates_an_account(admin_site):
    response = admin_site.post(
        "/api/admin/user_core/user/add/",
        {
            "email": "admin.added@der-witz-des-tages.local",
            "username": "hinzugefuegt",
            "password1": "flach-witz-Passwort-42",
            "password2": "flach-witz-Passwort-42",
            "is_active": "on",
            "account-TOTAL_FORMS": "0",
            "account-INITIAL_FORMS": "0",
            "account-MIN_NUM_FORMS": "0",
            "account-MAX_NUM_FORMS": "1",
        },
    )

    assert response.status_code == 302, response.content
    user = User.objects.get(email="admin.added@der-witz-des-tages.local")
    assert user.account is not None


def test_admin_approve_action_turns_a_submission_into_a_joke(admin_site, alice):
    from jokes.models import SubmittedJoke

    submitted = SubmittedJoke.objects.create(
        text="Ein brandneuer genehmigter Witz",
        created_by=User.objects.get(email=seed.email(seed.ALICE)),
    )

    response = admin_site.post(
        "/api/admin/jokes/submittedjoke/",
        {"action": "approve_joke", "_selected_action": [submitted.pk]},
    )

    assert response.status_code == 302
    assert Joke.objects.filter(text="Ein brandneuer genehmigter Witz").exists()
    assert not SubmittedJoke.objects.filter(pk=submitted.pk).exists()
