from jokes.signals import is_similar_joke


def test_identical_jokes_are_similar():
    assert is_similar_joke("Was ist grün?", "Was ist grün?")


def test_small_edits_still_count_as_similar():
    assert is_similar_joke("Was ist grün und klopft?", "Was ist grün und klopft!")


def test_different_jokes_are_not_similar():
    assert not is_similar_joke("Was ist grün?", "Treffen sich zwei Magnete.")


def test_threshold_is_respected():
    assert not is_similar_joke("abcdef", "abcxyz", threshold=0.9)
    assert is_similar_joke("abcdef", "abcxyz", threshold=0.5)
