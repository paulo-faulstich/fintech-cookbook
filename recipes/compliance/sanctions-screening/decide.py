"""The onboarding decision: approve, send to a person, or block.

Two policies for a name match:
- "review-all": every match goes to a person (the common default);
- "two-facts": a match is cleared automatically when two other facts on file disagree with the list record
  (country, and date of birth for a person or year established for a business). The clearance is written
  down with its reason. A missing fact, or one the list does not have, never clears anything.
A close match (score 0.90 or more) with nothing disagreeing is blocked under both policies.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from applications import Application
from screening import Match, Screener

LIKELY = 0.90
POSSIBLE = 0.80
HIGH_RISK_MCC = {"7995": "gambling", "5993": "tobacco", "6051": "crypto and money services", "5967": "direct marketing"}


@dataclass
class Decision:
    outcome: str  # "approved", "review" or "blocked"
    reasons: list[str] = field(default_factory=list)
    cleared: list[str] = field(default_factory=list)
    matches: list[tuple[str, Match]] = field(default_factory=list)  # (who, match) still open, for the reviewer


def parties(app: Application):
    yield "business", app.business, "entity", app.country, app.established
    for o in app.owners:
        yield f"owner {o.name}", o.name, "individual", o.country, o.dob


def describe(who: str, m: Match) -> str:
    return f"{who} ~ {m.matched_name} ({m.record.source} {m.record.uid}, score {m.score:.2f})"


def decide(app: Application, screener: Screener, policy: str = "two-facts") -> Decision:
    if policy not in ("two-facts", "review-all"):
        raise ValueError(policy)
    d = Decision("approved")

    if sum(o.pct for o in app.owners) < 75:
        d.outcome = "review"; d.reasons.append("owners listed hold less than 75%")
    for o in app.owners:
        if not o.dob:
            d.outcome = "review"; d.reasons.append(f"date of birth missing for {o.name}")
    if not app.established:
        d.outcome = "review"; d.reasons.append("year established missing")
    if app.mcc in HIGH_RISK_MCC:
        d.outcome = "review"; d.reasons.append(f"high-risk business type ({HIGH_RISK_MCC[app.mcc]})")

    for who, name, kind, place, born in parties(app):
        for m in screener.screen(name, kind, place, born, floor=POSSIBLE):
            disagree = [f for f in ("country", "born") if getattr(m, f) == "disagree"]
            if m.score >= LIKELY and not disagree:
                return Decision("blocked", [f"likely match: {describe(who, m)}"], matches=[(who, m)])
            if policy == "two-facts" and len(disagree) == 2:
                what = "date of birth" if kind == "individual" else "year established"
                d.cleared.append(f"{describe(who, m)}: country and {what} differ")
                continue
            d.outcome = "review"
            d.reasons.append(f"possible match: {describe(who, m)} (country {m.country}, "
                             f"{'birth' if kind == 'individual' else 'established'} {m.born})")
            d.matches.append((who, m))
    return d
