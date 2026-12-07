"""Name screening: normalize names, find candidates fast, score them, and say which facts agree."""
from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher

from lists import Record

LEGAL = {"llc", "inc", "ltd", "limited", "co", "company", "corp", "corporation", "sa", "s", "a", "gmbh", "plc",
         "the", "of", "and", "llp", "lp", "ag", "bv", "nv", "srl", "spa", "ooo", "oao", "zao", "pjsc", "jsc"}
# Words too common to find candidates with (they still count in the score).
COMMON = {"trading", "international", "group", "holding", "holdings", "services", "general", "industrial",
          "company", "global", "bank", "investment", "management", "import", "export", "al", "el", "bin", "abu"}
COUNTRY_SAME = {"usa": "united states", "us": "united states", "united states of america": "united states",
                "uk": "united kingdom", "great britain": "united kingdom", "russian federation": "russia",
                "korea, north": "north korea", "democratic people's republic of korea": "north korea",
                "iran, islamic republic of": "iran", "uae": "united arab emirates", "brasil": "brazil"}


def normalize(name: str) -> str:
    """Lowercase, strip accents and punctuation, drop legal suffixes, sort the words."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    words = [w for w in re.sub(r"[^a-z0-9 ]", " ", s).split() if w not in LEGAL]
    return " ".join(sorted(words))


def country(c: str | None) -> str:
    c = (c or "").strip().lower()
    return COUNTRY_SAME.get(c, c)


def similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, normalize(a), normalize(b)).ratio()


@dataclass(frozen=True)
class Match:
    record: Record
    matched_name: str
    score: float
    country: str  # "agree", "disagree", "missing" (we have no value) or "unknown" (the list has none)
    born: str     # same, for date of birth (person) or year established (business)


class Screener:
    def __init__(self, records: list[Record]) -> None:
        self.records = records
        self.index: dict[str, set[int]] = defaultdict(set)
        self.names: list[tuple[int, str, str]] = []  # (record index, original name, normalized)
        for i, r in enumerate(records):
            for n in (r.name, *r.aliases):
                norm = normalize(n)
                if not norm:
                    continue
                j = len(self.names)
                self.names.append((i, n, norm))
                for w in norm.split():
                    if len(w) >= 3 and w not in COMMON:
                        self.index[w[:4]].add(j)

    def candidates(self, name: str) -> set[int]:
        out: set[int] = set()
        for w in normalize(name).split():
            if len(w) >= 3 and w not in COMMON:
                out |= self.index.get(w[:4], set())
        return out

    def screen(self, name: str, kind: str, place: str | None, born: str | None, floor: float = 0.80) -> list[Match]:
        """List records of the same kind whose name or alias scores at or above `floor`, best first."""
        q = normalize(name)
        best: dict[int, tuple[float, str]] = {}
        for j in self.candidates(name):
            i, original, norm = self.names[j]
            if self.records[i].kind != kind:
                continue
            score = SequenceMatcher(None, q, norm).ratio()
            if score >= floor and score > best.get(i, (0, ""))[0]:
                best[i] = (score, original)
        out = []
        for i, (score, original) in best.items():
            r = self.records[i]
            facts = r.born if kind == "individual" else r.established
            out.append(Match(r, original, round(score, 3), _country(place, r.countries), _date(born, facts)))
        return sorted(out, key=lambda m: -m.score)


def _country(ours: str | None, theirs: list[str]) -> str:
    if not ours:
        return "missing"
    if not theirs:
        return "unknown"
    return "agree" if country(ours) in {country(t) for t in theirs} else "disagree"


def _date(ours: str | None, theirs: list[str]) -> str:
    """Compare on the year: a typo in the day should not clear anyone."""
    if not ours:
        return "missing"
    if not theirs:
        return "unknown"
    return "agree" if ours[:4] in {t[:4] for t in theirs} else "disagree"
