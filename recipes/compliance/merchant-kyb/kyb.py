"""The onboarding decision: approve, send to a person, or block.

Two policies for what to do with a possible name match:
- "review-all": every possible match goes to a person (the common default);
- "two-facts": a name match is cleared automatically when two other facts on file disagree with the list
  entry (country, and birth date or incorporation year). The clearance is written down with its reason.
  A missing fact never clears anything.
A likely match (very close name and no fact disagreeing) is blocked under both policies.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from data import Application, ListEntry
from screening import Match, screen

LIKELY = 0.90     # name score at or above this, with nothing disagreeing: block and escalate
POSSIBLE = 0.80   # name score at or above this: a possible match
HIGH_RISK_MCC = {"7995": "gambling", "5993": "tobacco", "6051": "crypto and money services", "5967": "direct marketing"}


@dataclass
class Decision:
    outcome: str  # "approved", "review" or "blocked"
    reasons: list[str] = field(default_factory=list)
    cleared: list[str] = field(default_factory=list)  # possible matches cleared automatically, and why


def _parties(app: Application):
    yield app.business, "entity", app.country, app.incorporated, "business"
    for o in app.owners:
        yield o.name, "individual", o.country, o.dob, f"owner {o.name}"


def decide(app: Application, watchlist: list[ListEntry], policy: str = "two-facts") -> Decision:
    if policy not in ("two-facts", "review-all"):
        raise ValueError(policy)
    d = Decision("approved")

    # 1. The file is complete: owners add up, and every fact screening relies on is there.
    if sum(o.pct for o in app.owners) < 75:
        d.outcome = "review"; d.reasons.append("owners listed hold less than 75%")
    for o in app.owners:
        if not o.dob:
            d.outcome = "review"; d.reasons.append(f"birth date missing for {o.name}")
    if not app.incorporated:
        d.outcome = "review"; d.reasons.append("incorporation year missing")

    # 2. Business type.
    if app.mcc in HIGH_RISK_MCC:
        d.outcome = "review"; d.reasons.append(f"high-risk business type ({HIGH_RISK_MCC[app.mcc]})")

    # 3. Sanctions screening of the business and every owner.
    for name, kind, country, born, who in _parties(app):
        for m in screen(name, kind, country, born, watchlist, floor=POSSIBLE):
            label = f"{who} ~ {m.entry.name} ({m.entry.uid}, score {m.score:.2f})"
            disagree = [f for f in ("country", "born") if getattr(m, f) == "disagree"]
            if m.score >= LIKELY and not disagree:
                return Decision("blocked", [f"likely match: {label}, list program {m.entry.program}"])
            if policy == "two-facts" and len(disagree) == 2:
                d.cleared.append(f"{label}: country and {'incorporation year' if kind == 'entity' else 'birth date'} differ")
                continue
            d.outcome = "review"
            d.reasons.append(f"possible match: {label}")
    return d
