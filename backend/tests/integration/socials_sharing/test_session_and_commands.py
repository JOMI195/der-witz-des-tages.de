from io import StringIO
from unittest.mock import patch

import pytest
from django.core.cache import cache
from django.core.management import call_command
from instagrapi import Client

from socials_sharing.instagram import instagram
from socials_sharing.instagram.session import CACHE_KEY, InstagramSessionHandler


class TestSessionCache:
    def test_empty_cache_has_no_session(self):
        assert InstagramSessionHandler.get_cached_session() is None

    def test_a_session_of_the_current_app_version_is_restored(self):
        session = {"device_settings": Client().device_settings}
        InstagramSessionHandler.save_cached_session(session)

        assert InstagramSessionHandler.get_cached_session() == session

    def test_a_session_of_an_outdated_app_version_is_dropped(self):
        InstagramSessionHandler.save_cached_session(
            {"device_settings": {"app_version": "1.0.0"}}
        )

        assert InstagramSessionHandler.get_cached_session() is None
        assert cache.get(CACHE_KEY) is None


def test_login_without_credentials_fails(monkeypatch):
    monkeypatch.delenv("INSTAGRAM_USERNAME", raising=False)

    with pytest.raises(Exception, match="credentials not configured"):
        instagram.login_user_to_instagram()


def test_login_with_credentials_caches_the_session():
    with (
        patch.object(Client, "login") as login,
        patch.object(Client, "get_timeline_feed"),
    ):
        client = instagram.login_user_to_instagram()

    login.assert_called_once()
    assert cache.get(CACHE_KEY) == client.get_settings()


@pytest.mark.django_db
class TestCommands:
    def test_render_seo_warns_without_template(self, settings, tmp_path):
        settings.SEO_DIR = tmp_path
        out = StringIO()

        call_command("render_seo", stdout=out)

        assert "Nothing rendered" in out.getvalue()

    def test_render_seo_lists_the_written_files(self, settings, tmp_path):
        settings.SEO_DIR = tmp_path
        (tmp_path / "template.html").write_text(
            '<html><head></head><body><div id="root"></div></body></html>'
        )
        out = StringIO()

        call_command("render_seo", stdout=out)

        assert "rendered 4 files" in out.getvalue()

    def test_backfill_status_reports_the_budget(self):
        out = StringIO()

        call_command("backfill_instagram_feed", "--status", stdout=out)

        assert "daily cap:" in out.getvalue()
        assert "cooldown:           none" in out.getvalue()

    def test_backfill_dry_run_lists_without_posting(self):
        out = StringIO()

        with patch("socials_sharing.backfill.post_next") as post_next:
            call_command(
                "backfill_instagram_feed",
                "--dry-run",
                "--since",
                "2000-01-01",
                stdout=out,
                stderr=StringIO(),
            )

        post_next.assert_not_called()
        assert "joke(s) waiting since 2000-01-01" in out.getvalue()

    def test_backfill_posts_up_to_the_limit(self):
        out = StringIO()
        results = [
            {"joke_id": 1, "day": "01.01.2026", "media_pk": "a", "remaining": 1},
            {"skipped": "budget spent"},
        ]

        with patch("socials_sharing.backfill.post_next", side_effect=results):
            call_command("backfill_instagram_feed", "--limit", "3", stdout=out)

        assert "posted joke 1" in out.getvalue()
        assert "stopped: budget spent" in out.getvalue()
        assert "posted 1 image(s)" in out.getvalue()
