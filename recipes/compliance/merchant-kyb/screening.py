"""Name screening against a watchlist: normalize, compare, and say which other facts agree."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher

from data import ListEntry

LEGAL_SUFFIXES = {"llc", "inc", "ltd", "limited", "co", "company", "corp", "corporation", "sa", "gmbh", "plc", "the"}


def normalize(name: str) -> str:
    """Lowercase, strip accents and punctuation, drop legal suffixes, sort the words."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    words = [w for w in re.sub(r"[^a-z0-9 ]", " ", s).split() if w not in LEGAL_SUFFIXES]
    return " ".join(sorted(words))


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, normalize(a), normalize(b)).ratio()


@dataclass(frozen=True)
class Match:
    entry: ListEntry
    score: float
    country: str  # "agree", "disagree" or "missing"
    born: str


def _compare(ours: str | None, theirs: str, kind: str) -> str:
    if not ours:
        return "missing"
    if kind == "entity":
        return "agree" if ours[:4] == theirs[:4] else "disagree"
    return "agree" if ours == theirs else "disagree"


def screen(name: str, kind: str, country: str | None, born: str | None,
           watchlist: list[ListEntry], floor: float = 0.80) -> list[Match]:
    """Every list entry of the same kind whose name (or alias) scores at or above `floor`."""
    out = []
    for e in watchlist:
        if e.kind != kind:
            continue
        score = max(similarity(name, n) for n in (e.name, *e.aliases))
        if score >= floor:
            out.append(Match(e, round(score, 3), _compare(country, e.country, "country"), _compare(born, e.born, kind)))
    return sorted(out, key=lambda m: -m.score)
