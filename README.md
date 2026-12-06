# fintech-cookbook

**Runnable recipes for moving, holding and lending money — not trading.**

Each recipe is a small, working piece of financial software: a refund agent with limits, merchant
onboarding with sanctions screening, a cross-border payout, a reconciliation agent. Every one runs with
one command on fake data or a sandbox, can be read in 30 minutes, and says which product decision it
makes and how you would measure it.

> Built by [Paulo Faulstich](https://paulofaulstich.com), a product manager who still builds.
> Nothing here moves real money. Sandboxes, test networks and simulated rails only.

**[Get each new recipe by email](https://fintech-cookbook.beehiiv.com/subscribe)**, one every two weeks.

## What counts as a recipe

A recipe gets in if it does two things:

1. **It moves, holds, lends or proves money for a business.** Payments, banking, credit, compliance,
   wallets and stablecoins are in. Trading, speculation and DeFi yield are out.
2. **It runs with one command.** `make demo` inside the recipe folder, on fake data or a public sandbox,
   with no account to open except where a sandbox key is free.

Every recipe has the same parts:

| Part | What it answers |
|---|---|
| `README.md` | The problem, who has it, the one decision the recipe makes, and the metric that says it works |
| `make demo` | The recipe running end to end, in the terminal |
| `make test` | Tests, and evals where an AI agent is involved |
| `SKILL.md` | How an AI coding agent should use or extend the recipe |

## Recipes

| # | Recipe | Category | Status |
|---|---|---|---|
| 1 | Refund agent with limits: acts alone or asks for approval, with an audit trail and evals | Agents and building blocks | Coming 20 Dec 2026 |
| 2 | Merchant KYB with OFAC screening, and time to first payment as the metric | Compliance and identity | Coming 3 Jan 2027 |
| 3 | Brazil to US payout: Pix to USDC on a test network to ACH, with Pix and ACH simulated | Rails and stablecoins | Coming 17 Jan 2027 |
| 4 | Reconciliation exceptions agent: a ledger against the Stripe sandbox | Agents and integrations | Coming 31 Jan 2027 |
| 5 | An agent that pays for an API through x402, inside a budget | Agentic payments | Coming 14 Feb 2027 |

New recipes come out every two weeks. [Subscribe](https://fintech-cookbook.beehiiv.com/subscribe) to get them by email.

## Shared building blocks

[`lib/cookbook`](lib/cookbook) holds what several recipes need, with no dependencies beyond Python's
standard library:

- **`ledger`**: a minimal double-entry ledger. Amounts in integer minor units, every entry balances,
  entries are never edited (a reversal is a new entry), and an idempotency key stops a retry from
  posting twice.
- **`fakes`**: deterministic fake merchants, customers and payments, so a demo looks the same every run.

```bash
make test    # the library's tests
```

## Layout

```
lib/cookbook/        shared ledger and fake data
recipes/_template/   copy this to start a recipe
recipes/<nn>-<name>/ one folder per recipe
```

## Contributing

Issues with a problem you would like to see as a recipe are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
