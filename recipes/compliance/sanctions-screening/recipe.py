"""Sanctions screening for merchants: at onboarding and every day after.

`make demo` screens a few applications against the lists, shows what a reviewer gets, and compares two
policies on 200 invented applicants. With no download yet it uses small invented fixtures; after
`make update-lists` it uses the real OFAC SDN and UK Sanctions List.
"""
from __future__ import annotations

import statistics

from agent import memo
from applications import SHOWCASE, generated, planted
from cookbook import Ledger
from decide import decide
from lists import latest
from screening import Screener

REVIEW_HOURS = 26  # assumption: a person clears the review queue within one business day


class NotApproved(Exception):
    pass


def accept_payment(ledger: Ledger, app, decision, amount: int, payment_id: str):
    """The gate: a merchant takes payments only once approved."""
    if decision.outcome != "approved":
        raise NotApproved(f"{app.business} is {decision.outcome}; payment {payment_id} refused")
    return ledger.transfer("cash", f"merchant_payable:{app.id}", amount, memo=f"first payment {payment_id}",
                           idempotency_key=payment_id)


def measure(apps, screener: Screener, policy: str) -> dict:
    hours, auto, reviews, leaks, wrong_blocks = [], 0, 0, 0, 0
    for a in apps:
        d = decide(a, screener, policy)
        auto += d.outcome == "approved"
        reviews += d.outcome == "review"
        leaks += d.outcome == "approved" and a.truth == "sanctioned"
        wrong_blocks += d.outcome == "blocked" and a.truth == "clean"
        final = d.outcome if d.outcome != "review" else ("blocked" if a.truth == "sanctioned" else "approved")
        if final == "approved":
            hours.append((REVIEW_HOURS if d.outcome == "review" else 0) + a.first_sale_hours)
    return {"approved_automatically": auto, "sent_to_a_person": reviews,
            "median_hours_to_first_payment": statistics.median(hours) if hours else 0,
            "sanctioned_approved": leaks, "clean_blocked": wrong_blocks}


def run(n: int = 200, seed: int = 7, quiet: bool = False) -> dict:
    say = (lambda *a: None) if quiet else print
    records, label = latest()
    screener = Screener(records)
    say(f"Lists: {len(records):,} records from {label}\n")

    apps = sorted(SHOWCASE + planted(records, seed), key=lambda a: a.id)
    ledger = Ledger()
    reviews = []
    for i, app in enumerate(apps, 1):
        d = decide(app, screener)
        say(f"  {d.outcome.upper():9} {app.business} ({app.country})")
        for r in d.reasons:
            say(f"            - {r}")
        for c in d.cleared:
            say(f"            - cleared: {c}")
        if d.outcome == "review" and d.matches:
            reviews.append((app, d))
        try:
            accept_payment(ledger, app, d, 25_00, f"pay_{i:03d}")
        except NotApproved as e:
            if d.outcome == "blocked":
                say(f"            - {e}")
    ledger.check()

    if reviews:
        say("\nThe review agent's memo, for each application in the queue because of a name match\n")
        for app, d in reviews:
            m, by = memo(app, d)
            say(f"  {app.business}: recommends {m['recommendation'].upper()} ({by})")
            say(f"    {m['memo']}\n")

    pool = generated(records, n, seed)
    before, after = measure(pool, screener, "review-all"), measure(pool, screener, "two-facts")
    say(f"Same {n} invented applicants, two ways to handle a name match\n")
    say(f"  {'':32}{'every match to a person':>25}{'clear on two facts':>21}")
    for label_, k in [("approved automatically", "approved_automatically"), ("sent to a person", "sent_to_a_person"),
                      ("median hours to first payment", "median_hours_to_first_payment"),
                      ("sanctioned approved", "sanctioned_approved"), ("clean blocked", "clean_blocked")]:
        say(f"  {label_:32}{before[k]:>25}{after[k]:>21}")
    say(f"\n  A review is assumed to take {REVIEW_HOURS} hours. 'Sanctioned approved' must stay at 0.")
    return {"review-all": before, "two-facts": after, "records": len(records)}


if __name__ == "__main__":
    run()
