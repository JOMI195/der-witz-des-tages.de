from jokes.sharableImage.template import get_random_color, get_random_rotations


def test_rotations_tilt_image_and_card_in_opposite_directions():
    for _ in range(20):
        negative, positive = sorted(get_random_rotations())

        assert -3 <= negative <= -1
        assert 1 <= positive <= 3


def test_random_color_is_picked_from_the_given_list():
    assert get_random_color(["#123456"]) == "#123456"
