import pytest
from django.contrib.auth.tokens import default_token_generator
from djoser.utils import encode_uid

from joke_newsletter.models import NewsletterReciever
from tests.support import seed
from tests.support.factories import UserFactory
from user_core.models import User

pytestmark = pytest.mark.django_db

USERS = "/api/auth/users/"
ME = "/api/auth/users/me/"
STRONG_PASSWORD = "flach-witz-Passwort-42"


def register(client, email="new.user@der-witz-des-tages.local", username="neuling"):
    return client.post(
        USERS,
        {
            "email": email,
            "username": username,
            "password": STRONG_PASSWORD,
            "re_password": STRONG_PASSWORD,
        },
        format="json",
    )


def activation_payload(user):
    return {
        "uid": encode_uid(user.pk),
        "token": default_token_generator.make_token(user),
    }


class TestRegistration:
    def test_creates_an_inactive_user_with_an_account_and_mails_the_activation(
        self, client, mailoutbox
    ):
        response = register(client)

        assert response.status_code == 201
        user = User.objects.get(email="new.user@der-witz-des-tages.local")
        assert not user.is_active
        assert user.account.recieves_newsletter is False
        assert len(mailoutbox) == 1
        assert mailoutbox[0].to == ["new.user@der-witz-des-tages.local"]
        assert "auth/users/activate/" in mailoutbox[0].body

    def test_rejects_mismatching_passwords(self, client):
        response = client.post(
            USERS,
            {
                "email": "x@der-witz-des-tages.local",
                "username": "x",
                "password": STRONG_PASSWORD,
                "re_password": STRONG_PASSWORD + "!",
            },
            format="json",
        )

        assert response.status_code == 400

    def test_rejects_a_taken_email(self, client):
        response = register(client, email=seed.email(seed.ALICE))

        assert response.status_code == 400
        assert "email" in response.data

    def test_blacklisted_username_raises(self, client):
        """Known bug: create_user raises ValueError, so the API answers 500, not 400."""
        with pytest.raises(ValueError):
            register(client, username="Hitler")

    def test_activation_activates_and_sends_the_confirmation(self, client, mailoutbox):
        register(client)
        user = User.objects.get(email="new.user@der-witz-des-tages.local")
        mailoutbox.clear()

        response = client.post(
            f"{USERS}activation/", activation_payload(user), format="json"
        )

        assert response.status_code == 204
        user.refresh_from_db()
        assert user.is_active
        assert len(mailoutbox) == 1

    def test_activation_with_a_bad_token_fails(self, client):
        register(client)
        user = User.objects.get(email="new.user@der-witz-des-tages.local")

        response = client.post(
            f"{USERS}activation/",
            {"uid": encode_uid(user.pk), "token": "wrong-token"},
            format="json",
        )

        assert response.status_code == 400

    def test_existing_newsletter_subscription_is_carried_over(self, client):
        response = register(client, email=seed.active_reciever()["email"])

        assert response.status_code == 201
        user = User.objects.get(email=seed.active_reciever()["email"])
        assert user.account.recieves_newsletter is True


class TestJwt:
    def test_create_returns_an_access_and_a_refresh_token(self, client):
        email, password = seed.credentials(seed.ALICE)

        response = client.post(
            "/api/auth/jwt/create/",
            {"email": email, "password": password},
            format="json",
        )

        assert response.status_code == 200
        assert set(response.data) == {"access", "refresh"}

    def test_wrong_password_is_rejected(self, client):
        response = client.post(
            "/api/auth/jwt/create/",
            {"email": seed.email(seed.ALICE), "password": "wrong"},
            format="json",
        )

        assert response.status_code == 401

    def test_inactive_user_cannot_sign_in(self, client):
        user = UserFactory(is_active=False)

        response = client.post(
            "/api/auth/jwt/create/",
            {"email": user.email, "password": "factory-pass1"},
            format="json",
        )

        assert response.status_code == 401

    def test_refresh_issues_a_new_access_token(self, alice):
        response = alice.post(
            "/api/auth/jwt/refresh/", {"refresh": alice.refresh_token}, format="json"
        )

        assert response.status_code == 200
        assert "access" in response.data

    def test_verify_accepts_a_valid_and_rejects_a_forged_token(self, alice):
        valid = alice.post(
            "/api/auth/jwt/verify/", {"token": alice.access_token}, format="json"
        )
        forged = alice.post(
            "/api/auth/jwt/verify/", {"token": alice.access_token + "x"}, format="json"
        )

        assert valid.status_code == 200
        assert forged.status_code == 401


class TestMe:
    def test_requires_authentication(self, client):
        assert client.get(ME).status_code == 401

    def test_returns_the_wire_format_the_spa_reads(self, alice):
        response = alice.get(ME)

        assert response.status_code == 200
        assert set(response.data) == {"id", "email", "username", "account"}
        assert response.data["email"] == seed.email(seed.ALICE)
        assert response.data["account"] == {"recieves_newsletter": True}

    def test_patch_changes_username_but_not_email(self, bob):
        response = bob.patch(
            ME,
            {"username": "bobby", "email": "other@der-witz-des-tages.local"},
            format="json",
        )

        assert response.status_code == 200
        assert response.data["username"] == "bobby"
        assert response.data["email"] == seed.email(seed.BOB)

    def test_patch_account_subscribes_to_the_newsletter(self, bob):
        response = bob.patch(
            ME, {"account": {"recieves_newsletter": True}}, format="json"
        )

        assert response.status_code == 200
        assert response.data["account"] == {"recieves_newsletter": True}
        assert NewsletterReciever.objects.get(email=seed.email(seed.BOB)).is_active

    def test_patch_account_unsubscribes_from_the_newsletter(self, alice):
        response = alice.patch(
            ME, {"account": {"recieves_newsletter": False}}, format="json"
        )

        assert response.status_code == 200
        assert not NewsletterReciever.objects.filter(
            email=seed.email(seed.ALICE)
        ).exists()

    def test_users_list_only_shows_yourself(self, alice):
        response = alice.get(USERS)

        assert response.status_code == 200
        assert [user["email"] for user in response.data] == [seed.email(seed.ALICE)]

    def test_destroy_by_id_is_not_allowed(self, alice):
        user = User.objects.get(email=seed.email(seed.ALICE))

        assert alice.delete(f"{USERS}{user.pk}/").status_code == 405


class TestDeleteMe:
    def test_wrong_password_keeps_the_account(self, client_for):
        carol = client_for(seed.CAROL)

        response = carol.delete(ME, {"password": "wrong"}, format="json")

        assert response.status_code == 400
        assert User.objects.get(email=seed.email(seed.CAROL)).is_active

    def test_correct_password_soft_deletes_anonymizes_and_mails(
        self, client_for, mailoutbox
    ):
        carol = client_for(seed.CAROL)
        user = User.objects.get(email=seed.email(seed.CAROL))
        _, password = seed.credentials(seed.CAROL)

        response = carol.delete(ME, {"password": password}, format="json")

        assert response.status_code == 204
        user.refresh_from_db()
        assert user.is_deleted
        assert not user.is_active
        assert user.email.endswith("@deleted.de")
        assert user.username != seed.CAROL
        assert mailoutbox[-1].to == [seed.email(seed.CAROL)]

    def test_anonymize_false_keeps_the_username(self, client_for):
        carol = client_for(seed.CAROL)
        user = User.objects.get(email=seed.email(seed.CAROL))
        _, password = seed.credentials(seed.CAROL)

        carol.delete(ME, {"password": password, "anonymize": False}, format="json")

        user.refresh_from_db()
        assert user.is_deleted
        assert user.username == seed.CAROL

    def test_deleted_user_cannot_sign_in_anymore(self, client, client_for):
        carol = client_for(seed.CAROL)
        email, password = seed.credentials(seed.CAROL)
        carol.delete(ME, {"password": password}, format="json")

        response = client.post(
            "/api/auth/jwt/create/",
            {"email": email, "password": password},
            format="json",
        )

        assert response.status_code == 401


class TestPasswords:
    def test_set_password_changes_it_and_mails_a_confirmation(
        self, client, client_as, mailoutbox
    ):
        user = UserFactory()
        signed_in = client_as(user)

        response = signed_in.post(
            f"{USERS}set_password/",
            {
                "current_password": "factory-pass1",
                "new_password": STRONG_PASSWORD,
                "re_new_password": STRONG_PASSWORD,
            },
            format="json",
        )

        assert response.status_code == 204
        assert len(mailoutbox) == 1
        login = client.post(
            "/api/auth/jwt/create/",
            {"email": user.email, "password": STRONG_PASSWORD},
            format="json",
        )
        assert login.status_code == 200

    def test_reset_password_mails_a_link_and_confirm_sets_the_new_one(
        self, client, mailoutbox
    ):
        user = UserFactory()

        response = client.post(
            f"{USERS}reset_password/", {"email": user.email}, format="json"
        )

        assert response.status_code == 204
        assert "auth/users/password-reset/" in mailoutbox[0].body

        confirm = client.post(
            f"{USERS}reset_password_confirm/",
            {
                **activation_payload(user),
                "new_password": STRONG_PASSWORD,
                "re_new_password": STRONG_PASSWORD,
            },
            format="json",
        )

        assert confirm.status_code == 204
        user.refresh_from_db()
        assert user.check_password(STRONG_PASSWORD)

    def test_reset_password_for_an_unknown_email_does_not_leak(
        self, client, mailoutbox
    ):
        response = client.post(
            f"{USERS}reset_password/",
            {"email": "nobody@der-witz-des-tages.local"},
            format="json",
        )

        assert response.status_code == 204
        assert mailoutbox == []
