import re
from types import SimpleNamespace
from unittest.mock import patch

from jokes.sharableImage import template
from jokes.sharableImage.template import get_random_color, get_random_rotations


def test_rotations_tilt_image_and_card_in_opposite_directions():
    for _ in range(20):
        negative, positive = sorted(get_random_rotations())

        assert -3 <= negative <= -1
        assert 1 <= positive <= 3


def test_random_color_is_picked_from_the_given_list():
    assert get_random_color(["#123456"]) == "#123456"


def render_both():
    with (
        patch.object(template, "get_base64_image_from_url", return_value="logo"),
        patch.object(template, "get_base64_image_from_imagefield", return_value="pic"),
    ):
        return template.get_shareable_image_html_templates(
            joke=SimpleNamespace(text="Was ist grün?"), image_field=None
        )


def test_feed_is_square_and_story_is_nine_by_sixteen():
    feed, story = render_both()

    assert "width: 1080px" in feed and "height: 1080px" in feed
    assert "width: 1080px" in story and "height: 1920px" in story
    assert "Was ist grün?" in feed and "Was ist grün?" in story


def test_feed_and_story_share_rotation_and_color():
    feed, story = render_both()

    def style(html):
        return (
            re.findall(r"rotate\(([-\d.]+)deg\)", html),
            re.search(r"background: (#\w+);", html).group(1),
        )

    assert style(feed) == style(story)
