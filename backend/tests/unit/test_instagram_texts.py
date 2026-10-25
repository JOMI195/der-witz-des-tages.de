from socials_sharing.instagram.instagram import (
    CAPTION_MAX_LENGTH,
    build_accessibility_text,
    build_caption,
)


def test_caption_names_the_day_and_fits_instagrams_limit():
    caption = build_caption("24.12.2025")

    assert "Der Witz des Tages vom 24.12.2025" in caption
    assert len(caption) <= CAPTION_MAX_LENGTH


def test_accessibility_text_contains_the_joke_and_the_day():
    text = build_accessibility_text("Was ist grün?", "01.01.2026")

    assert "Was ist grün?" in text
    assert "01.01.2026" in text
