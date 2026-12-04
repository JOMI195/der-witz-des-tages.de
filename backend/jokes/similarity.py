from collections.abc import Iterable
from dataclasses import dataclass

from rapidfuzz import fuzz, process, utils

SIMILARITY_THRESHOLD = 80


def normalize(text: str) -> str:
    return " ".join(utils.default_process(text).split())


def is_similar_joke(submitted_text, existing_text, threshold=0.8):
    score = fuzz.ratio(normalize(submitted_text), normalize(existing_text))
    return score >= threshold * 100


@dataclass(frozen=True)
class Match:
    pk: int
    text: str
    score: float
    kind: str


class JokeIndex:
    def __init__(self, kind: str):
        self.kind = kind
        self._pks: list[int] = []
        self._texts: list[str] = []
        self._normalized: list[str] = []

    @classmethod
    def from_pairs(cls, pairs: Iterable[tuple[int, str]], kind: str) -> "JokeIndex":
        index = cls(kind)
        for pk, text in pairs:
            index.add(pk, text)
        return index

    def add(self, pk: int, text: str) -> None:
        self._pks.append(pk)
        self._texts.append(text)
        self._normalized.append(normalize(text))

    def best_match(self, text: str) -> Match | None:
        found = process.extractOne(
            normalize(text),
            self._normalized,
            scorer=fuzz.ratio,
            processor=None,
            score_cutoff=SIMILARITY_THRESHOLD,
        )
        if found is None:
            return None
        _, score, position = found
        return Match(
            pk=self._pks[position],
            text=self._texts[position],
            score=score,
            kind=self.kind,
        )
