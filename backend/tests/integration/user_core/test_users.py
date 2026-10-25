from datetime import timedelta

import pytest
from django.contrib.admin.sites import site
from django.test import RequestFactory
from django.utils import timezone
from freezegun import freeze_time

from joke_newsletter.models import NewsletterReciever
from tests.support.factories import NewsletterRecieverFactory, UserFactory
from user_accounts.models import Account
from user_core.models import User
from user_core.tasks import delete_inactive_users

pytestmark = pytest.mark.django_db


def test_create_user_also_creates_the_account():
    user = User.objects.create_user(
        email="Neu@Der-Witz-Des-Tages.local", username="neu", password="x"
    )

    assert user.email == "Neu@der-witz-des-tages.local"
    assert Account.objects.get(user=user).recieves_newsletter is False
    assert not user.is_active


def test_create_user_requires_an_email():
    with pytest.raises(ValueError):
        User.objects.create_user(email="", username="leer")


def test_create_superuser_is_staff_and_active():
    user = User.objects.create_superuser(
        email="chef@der-witz-des-tages.local", username="chef", password="x"
    )

    assert user.is_staff
    assert user.is_active
    assert user.has_perm("anything")


def test_delete_is_a_soft_delete_that_drops_the_subscription():
    user = UserFactory()
    user.account.recieves_newsletter = True
    user.account.save()
    email = user.email
    assert NewsletterReciever.objects.filter(email=email).exists()

    user.delete()

    user.refresh_from_db()
    assert user.is_deleted
    assert not user.is_active
    assert user.email.endswith("@deleted.de")
    assert user.account.recieves_newsletter is False
    assert not NewsletterReciever.objects.filter(email=email).exists()


def test_admin_delete_is_a_soft_delete_too():
    user = UserFactory(is_staff=True)
    request = RequestFactory().post("/")

    site._registry[User].delete_model(request, user)

    user.refresh_from_db()
    assert user.is_deleted
    assert not user.is_staff
    assert User.objects.filter(pk=user.pk).exists()


def test_inactive_users_are_removed_after_a_day():
    stale = UserFactory(is_active=False)
    fresh = UserFactory(is_active=False)
    active = UserFactory()
    User.objects.filter(pk__in=[stale.pk, active.pk]).update(
        date_joined=timezone.now() - timedelta(hours=25)
    )

    result = delete_inactive_users()

    assert result == "Deleted 1 inactive users."
    assert not User.objects.filter(pk=stale.pk).exists()
    assert User.objects.filter(pk__in=[fresh.pk, active.pk]).count() == 2


def test_account_flag_follows_the_newsletter_reciever():
    user = UserFactory()
    reciever = NewsletterRecieverFactory(email=user.email, is_active=True)

    user.account.refresh_from_db()
    assert user.account.recieves_newsletter is True

    reciever.delete()

    user.account.refresh_from_db()
    assert user.account.recieves_newsletter is False


@freeze_time("2026-03-01 12:00")
def test_hard_deleting_an_account_removes_the_subscription():
    user = UserFactory()
    user.account.recieves_newsletter = True
    user.account.save()

    user.account.delete()

    assert not NewsletterReciever.objects.filter(email=user.email).exists()
