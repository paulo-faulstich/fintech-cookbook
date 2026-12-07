"""Merchant onboarding with sanctions screening, measured by time to first payment.

`python3 recipe.py` prints twelve applications and what happened to each, then compares two screening
policies on 200 applications. Everything is invented; nothing here is a real sanctioned party.
"""
from __future__ import annotations

import statistics

from cookbook import Ledger, format_amount
from data import SHOWCASE, WATCHLIST, applications
from kyb import decide

REVIEW_HOURS = 26  # assumption: a person clears the review queue within one business day


class NotApproved(Exception):
    pass


def accept_payment(ledger: Ledger, app, decision, amount: int, payment_id: str):
    """The gate: a merchant takes payments only once approved."""
    if decision.outcome != "approved":
        raise NotApproved(f"{app.business} is {decision.outcome}; payment {payment_id} refused")
    return ledger.transfer("cash", f"merchant_payable:{app.id}", amount, memo=f"first payment {payment_id}",
                           idempotency_key=payment_id)


def outcome_after_review(app, decision) -> str:
    """A person reviews what the policy sent them; we assume they reach the right answer."""
    if decision.outcome != "review":
        return decision.outcome
    return "blocked" if app.truth == "sanctioned" else "approved"


def measure(apps, policy: str) -> dict:
    hours, auto, reviews, wrongly_approved, wrongly_blocked = [], 0, 0, 0, 0
    for a in apps:
        d = decide(a, WATCHLIST, policy)
        if d.outcome == "approved":
            auto += 1
            if a.truth == "sanctioned":
                wrongly_approved += 1
        if d.outcome == "review":
            reviews += 1
        if d.outcome == "blocked" and a.truth == "clean":
            wrongly_blocked += 1
        final = outcome_after_review(a, d)
        if final == "approved":
            hours.append((REVIEW_HOURS if d.outcome == "review" else 0) + a.first_sale_hours)
    return {
        "applications": len(apps),
        "approved_automatically": auto,
        "sent_to_a_person": reviews,
        "median_hours_to_first_payment": statistics.median(hours),
        "sanctioned_approved": wrongly_approved,
        "clean_blocked": wrongly_blocked,
    }


def run(n: int = 200, seed: int = 7, quiet: bool = False) -> dict:
    say = (lambda *a: None) if quiet else print
    ledger = Ledger()

    say("Twelve merchant applications, screened against an invented watchlist\n")
    for i, app in enumerate(SHOWCASE, 1):
        d = decide(app, WATCHLIST, "two-facts")
        mark = {"approved": "APPROVED", "review": "REVIEW  ", "blocked": "BLOCKED "}[d.outcome]
        say(f"  {mark}  {app.business} ({app.country})")
        for r in d.reasons:
            say(f"            - {r}")
        for c in d.cleared:
            say(f"            - cleared: {c}")
        try:
            accept_payment(ledger, app, d, 25_00, f"pay_{i:03d}")
        except Exception as e:
            if d.outcome == "blocked":
                say(f"            - {e}")
    ledger.check()
    approved = [e for e in ledger.entries()]
    say(f"\n  {len(approved)} merchants took a first payment; "
        f"{format_amount(sum(abs(l.amount) for e in approved for l in e.lines) // 2, 'USD')} on the ledger, which balances.\n")

    apps = applications(n, seed)
    before, after = measure(apps, "review-all"), measure(apps, "two-facts")
    say(f"Same {n} applications, two ways to handle a possible match\n")
    say(f"  {'':34}{'every match to a person':>26}{'clear on two facts':>22}")
    rows = [("approved automatically", "approved_automatically"), ("sent to a person", "sent_to_a_person"),
            ("median hours to first payment", "median_hours_to_first_payment"),
            ("sanctioned merchants approved", "sanctioned_approved"), ("clean merchants blocked", "clean_blocked")]
    for label, k in rows:
        say(f"  {label:34}{before[k]:>26}{after[k]:>22}")
    say(f"\n  A review is assumed to take {REVIEW_HOURS} hours. Sanctioned merchants approved must stay at 0.")
    return {"review-all": before, "two-facts": after}


if __name__ == "__main__":
    run()
