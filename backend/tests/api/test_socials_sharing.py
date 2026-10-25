from unittest.mock import patch

import pytest

pytestmark = pytest.mark.django_db

SHARE = "/api/socials_sharing/share_on_socials/"


def test_is_admin_only(alice):
    assert alice.post(SHARE, {"platforms": "instagram"}).status_code == 403


def test_unknown_platform_is_rejected(admin):
    assert admin.post(SHARE, {"platforms": "tiktok"}).status_code == 400


def test_instagram_starts_the_task(admin):
    with patch("socials_sharing.views.share_on_socials_instagram.delay") as delay:
        response = admin.post(SHARE, {"platforms": "instagram"})

    assert response.status_code == 202
    delay.assert_called_once_with()
