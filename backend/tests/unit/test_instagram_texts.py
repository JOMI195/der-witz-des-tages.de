import random

from instagrapi import Client

from socials_sharing.instagram.instagram import (
    CAPTION_MAX_LENGTH,
    CORE_HASHTAGS,
    apply_german_device,
    build_accessibility_text,
    build_caption,
)


def test_caption_names_the_day_and_fits_instagrams_limit():
    for seed in range(50):
        caption = build_caption("24.12.2025", rng=random.Random(seed))

        assert "24.12.2025" in caption
        assert len(caption) <= CAPTION_MAX_LENGTH


def test_caption_always_carries_the_core_hashtags_and_no_spam_tags():
    for seed in range(50):
        caption = build_caption("24.12.2025", rng=random.Random(seed))
        hashtags = [word for word in caption.split() if word.startswith("#")]

        assert set(CORE_HASHTAGS) <= set(hashtags)
        assert 7 <= len(hashtags) <= 11
        assert not {"#instagram", "#follow"} & set(hashtags)


def test_captions_vary_from_day_to_day():
    captions = {
        build_caption("24.12.2025", rng=random.Random(seed)) for seed in range(10)
    }

    assert len(captions) > 1


def test_accessibility_text_contains_the_joke_and_the_day():
    for seed in range(10):
        text = build_accessibility_text(
            "Was ist grün?", "01.01.2026", rng=random.Random(seed)
        )

        assert "Was ist grün?" in text
        assert "01.01.2026" in text


def test_client_poses_as_a_german_phone():
    client = Client()

    apply_german_device(client)

    assert client.locale == "de_DE"
    assert client.country == "DE"
    assert client.country_code == 49
    assert client.timezone_offset in (3600, 7200)
    assert "de_DE" in client.settings["user_agent"]
