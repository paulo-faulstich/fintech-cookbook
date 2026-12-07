---
name: sanctions-screening
description: Use when screening merchants, owners or counterparties against the OFAC SDN or UK Sanctions List, deciding which name matches a person must review, or rescreening live customers when the lists change.
---

# Sanctions screening for merchants

## What this recipe is for
Screening a business and its owners against official sanctions lists at onboarding and every day after,
clearing noisy name matches only on hard evidence, and drafting the reviewer's memo for the rest.
It is a starting point and a reference, not a certified screening system.

## How to run it
From this folder: `make demo` (no network), `make update-lists` (downloads OFAC SDN and the UK Sanctions
List, diffs against the last download, rescreens live merchants), `make screen FILE=x.csv`, `make eval`,
and `make test` before any change is done.

## Rules for changing it
- A missing fact, or one the list does not have, never clears a match. One differing fact is never enough.
- Every automatic clearance is recorded with its reason in `Decision.cleared`.
- No planted sanctioned applicant may be approved by any policy: the `Guardrail` test checks 30 seeds.
- The review agent only recommends. It never changes an outcome; a person decides.
- Fixtures are invented. Never copy real list entries into the repo; download them.
- If a change moves the numbers, update the tables in README.md in the same change.
- When you change the matcher, run `make eval` and add any new miss or false alarm to evals/hard_cases.csv.
