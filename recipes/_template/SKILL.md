---
name: recipe-name
description: One line on when an AI coding agent should use this recipe.
---

# Recipe name

## What this recipe is for
When to reach for it, and when not to.

## How to run it
`make demo` from this folder. `make test` before any change is done.

## Rules for changing it
- Amounts are integers in minor units. Never floats.
- Every money movement goes through `cookbook.Ledger`, so it balances and is idempotent.
- Fake data or a sandbox only. Never real credentials or account numbers.
- Keep the README's decision and metric true: if a change alters them, update the README in the same change.
