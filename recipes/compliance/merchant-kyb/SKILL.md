---
name: merchant-kyb
description: Use when building or changing merchant onboarding with sanctions screening, or when deciding which name matches a person must review.
---

# Merchant onboarding with sanctions screening

## What this recipe is for
Screening a new merchant and its owners against a watchlist before they can take payments, and clearing
noisy name matches without letting a real match through. Not for screening payments or ongoing monitoring.

## How to run it
`make demo` from this folder. `make test` before any change is done; the guardrail test must pass.

## Rules for changing it
- Fake data only. The watchlist in `data.py` is invented; never add real people or real list entries.
- A missing fact never clears a match. One differing fact is never enough to clear a match.
- Every automatic clearance is recorded with its reason in `Decision.cleared`.
- No sanctioned application may be approved by any policy: `Guardrail` in `tests/` checks 50 seeds.
- Amounts are integers in minor units, and payments go through `cookbook.Ledger`.
- If a change moves the numbers, update the table in README.md in the same change.
