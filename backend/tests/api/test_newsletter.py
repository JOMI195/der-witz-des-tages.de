import pytest

from joke_newsletter.models import NewsletterReciever
from tests.support import seed

pytestmark = pytest.mark.django_db

RECIEVERS = "/api/joke-newsletter/newsletter-reciever/"


class TestSubscribe:
    def test_creates_an_inactive_reciever_and_mails_the_activation(
        self, client, mailoutbox
    ):
        response = client.post(
            RECIEVERS, {"email": "fan@der-witz-des-tages.local"}, format="json"
        )

        assert response.status_code == 201
        assert response.data == {"reciever": "success"}
        reciever = NewsletterReciever.objects.get(email="fan@der-witz-des-tages.local")
        assert not reciever.is_active
        assert len(mailoutbox) == 1
        assert str(reciever.activation_token) in mailoutbox[0].body
        assert len(mailoutbox[0].attachments) == 1

    def test_existing_reciever_gets_the_activation_mail_again(self, client, mailoutbox):
        pending = seed.pending_reciever()

        response = client.post(RECIEVERS, {"email": pending["email"]}, format="json")

        assert response.status_code == 201
        assert NewsletterReciever.objects.filter(email=pending["email"]).count() == 1
        assert pending["activation_token"] in mailoutbox[0].body

    def test_invalid_email_is_rejected(self, client):
        response = client.post(RECIEVERS, {"email": "kein-email"}, format="json")

        assert response.status_code == 400

    def test_failed_mail_rolls_the_reciever_back(self, client, settings):
        settings.BRAND_DIR = settings.BASE_DIR / "does-not-exist"

        response = client.post(
            RECIEVERS, {"email": "fail@der-witz-des-tages.local"}, format="json"
        )

        assert response.status_code == 500
        assert not NewsletterReciever.objects.filter(
            email="fail@der-witz-des-tages.local"
        ).exists()


class TestActivate:
    def test_activates_and_mails_the_confirmation(self, client, mailoutbox):
        pending = seed.pending_reciever()

        response = client.post(
            f"{RECIEVERS}activate/",
            {"activation_token": pending["activation_token"]},
            format="json",
        )

        assert response.status_code == 200
        assert NewsletterReciever.objects.get(email=pending["email"]).is_active
        assert len(mailoutbox) == 1

    def test_already_active_is_rejected(self, client):
        active = seed.active_reciever()

        response = client.post(
            f"{RECIEVERS}activate/",
            {"activation_token": active["activation_token"]},
            format="json",
        )

        assert response.status_code == 400

    def test_missing_token_is_rejected(self, client):
        assert (
            client.post(f"{RECIEVERS}activate/", {}, format="json").status_code == 400
        )


class TestUnsubscribe:
    def test_deletes_the_reciever(self, client):
        active = seed.active_reciever()

        response = client.post(
            f"{RECIEVERS}unsubscribe/",
            {"unsubscribe_token": active["unsubscribe_token"]},
            format="json",
        )

        assert response.status_code == 200
        assert not NewsletterReciever.objects.filter(email=active["email"]).exists()

    def test_unknown_token_is_rejected(self, client):
        response = client.post(
            f"{RECIEVERS}unsubscribe/",
            {"unsubscribe_token": "99999999-9999-4999-8999-999999999999"},
            format="json",
        )

        assert response.status_code == 400

    def test_missing_token_is_rejected(self, client):
        assert (
            client.post(f"{RECIEVERS}unsubscribe/", {}, format="json").status_code
            == 400
        )

    def test_unsubscribing_a_users_address_clears_the_account_flag(self, client):
        from user_core.models import User

        reciever = NewsletterReciever.objects.get(email=seed.email(seed.ALICE))

        client.post(
            f"{RECIEVERS}unsubscribe/",
            {"unsubscribe_token": str(reciever.unsubscribe_token)},
            format="json",
        )

        user = User.objects.get(email=seed.email(seed.ALICE))
        assert user.account.recieves_newsletter is False


class TestDisabledRoutes:
    def test_list_is_not_public(self, client):
        assert client.get(RECIEVERS).status_code == 401

    def test_list_is_disabled_even_for_admins(self, admin):
        assert admin.get(RECIEVERS).status_code == 405
