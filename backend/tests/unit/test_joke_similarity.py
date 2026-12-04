from jokes.similarity import JokeIndex, is_similar_joke


def test_identical_jokes_are_similar():
    assert is_similar_joke("Was ist grün?", "Was ist grün?")


def test_small_edits_still_count_as_similar():
    assert is_similar_joke("Was ist grün und klopft?", "Was ist grün und klopft!")


def test_different_jokes_are_not_similar():
    assert not is_similar_joke("Was ist grün?", "Treffen sich zwei Magnete.")


def test_threshold_is_respected():
    assert not is_similar_joke("abcdef", "abcxyz", threshold=0.9)
    assert is_similar_joke("abcdef", "abcxyz", threshold=0.5)


def test_case_punctuation_and_spacing_are_ignored():
    assert is_similar_joke("Was ist GRÜN?!", "  was   ist grün ", threshold=1.0)


def test_index_returns_the_best_match_above_the_threshold():
    index = JokeIndex.from_pairs(
        [(1, "Treffen sich zwei Magnete."), (2, "Was ist grün und klopft?")],
        kind="joke",
    )

    match = index.best_match("was ist grün und klopft")

    assert (match.pk, match.text, match.score, match.kind) == (
        2,
        "Was ist grün und klopft?",
        100,
        "joke",
    )
    assert index.best_match("Ein ganz anderer Witz über Kekse") is None


def test_index_finds_added_entries():
    index = JokeIndex(kind="submission")
    assert index.best_match("Was ist grün?") is None

    index.add(7, "Was ist grün?")

    assert index.best_match("Was ist grün!").pk == 7
