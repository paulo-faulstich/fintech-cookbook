# Contributing

The most useful contribution is a problem: open an issue describing a money problem a business has,
who has it, and what a good outcome would be. If it fits the two rules in the README, it can become
a recipe.

For code:

- One recipe per folder, copied from `recipes/_template` into `recipes/<domain>/<name>`. The domain is the
  team that would own the problem (payments, payouts, compliance, ledger, banking, credit, wallets); an AI
  agent, a stablecoin or a sandbox is a tag in the README index, not a folder.
- `make demo` and `make test` must work from a clean checkout.
- Fake data or a public sandbox only. No real credentials, account numbers or customer data.
- Amounts in integer minor units (cents), never floats.
- Keep it readable in 30 minutes. If a recipe needs infrastructure to run, it is too big.
