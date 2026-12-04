from collections.abc import Iterable

from django.db import transaction

from .models import Joke, SubmittedJoke
from .similarity import JokeIndex, Match

APPROVED_JOKE_SELECTION_WEIGHT = 40


def _existing_jokes_index() -> JokeIndex:
    return JokeIndex.from_pairs(Joke.objects.values_list("id", "text"), kind="joke")


def approve_submissions(
    submissions: Iterable[SubmittedJoke],
) -> tuple[list[Joke], list[tuple[SubmittedJoke, Match]]]:
    """
    Approves every submission that is not too similar to an existing joke.

    Conflicting submissions stay open. Approved jokes join the index right away,
    so the second of two near-identical submissions in one batch is held back.
    """
    index = _existing_jokes_index()
    approved, conflicts = [], []

    for submission in submissions:
        match = index.best_match(submission.text)
        if match:
            conflicts.append((submission, match))
            continue

        with transaction.atomic():
            joke = Joke.objects.create(
                text=submission.text,
                created_by=submission.created_by,
                joke_of_the_day_selection_weight=APPROVED_JOKE_SELECTION_WEIGHT,
            )
            submission.delete()
        index.add(joke.pk, joke.text)
        approved.append(joke)

    return approved, conflicts


def find_conflicts(pks: Iterable[int] | None = None) -> dict[int, Match]:
    """
    Most similar existing joke, else most similar older pending submission, for
    the given submissions (all when pks is None): what a bulk approve holds back.
    """
    wanted = None if pks is None else set(pks)
    jokes = _existing_jokes_index()
    older = JokeIndex(kind="submission")
    conflicts = {}

    for pk, text in SubmittedJoke.objects.order_by("created_at", "pk").values_list(
        "pk", "text"
    ):
        if wanted is None or pk in wanted:
            match = jokes.best_match(text) or older.best_match(text)
            if match:
                conflicts[pk] = match
        older.add(pk, text)

    return conflicts
