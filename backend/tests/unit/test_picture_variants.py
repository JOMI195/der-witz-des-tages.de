from jokes.joke_picture.variants import variant_name, variant_names


def test_variant_sits_next_to_the_original():
    assert (
        variant_name("joke_pictures/abc/joke_7.jpg", "w400.webp")
        == "joke_pictures/abc/joke_7_w400.webp"
    )


def test_all_variants_are_listed_in_a_stable_order():
    assert variant_names("joke_pictures/abc/joke_7.jpg") == [
        "joke_pictures/abc/joke_7_w400.webp",
        "joke_pictures/abc/joke_7_w800.webp",
        "joke_pictures/abc/joke_7_w800.jpg",
    ]
