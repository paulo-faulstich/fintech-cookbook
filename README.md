<img src="assets/brand/readme-banner.png" alt="Fintech Cookbook: runnable recipes for products that move money." width="100%">

Each recipe is a small, working piece of financial software: a refund agent with limits, merchant
sanctions screening against the real OFAC list, a cross-border payout, a reconciliation agent. Each one runs with
one command on fake data or a sandbox, and explains the product decision behind it and how to measure
whether it worked.

> By [Paulo Faulstich](https://paulofaulstich.com), product leader in payments and fintech with roots in
> software engineering, and co-founder of two acquired startups.

**[Get each new recipe by email](https://paulofaulstich.com/fintech-cookbook/)**, one every two weeks.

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

Recipes live in a folder named after the business domain they belong to, meaning the team that would own
the problem at a fintech: `payments`, `payouts`, `compliance`, `ledger`, `banking`, `credit`, `wallets`.
What a recipe uses, such as an AI agent, a stablecoin or a sandbox, is a tag, not a folder.

| Recipe | What it shows | Tags |
|---|---|---|
| [Sanctions screening for merchants](recipes/compliance/sanctions-screening) | Screens merchants and owners against the real OFAC SDN and UK Sanctions List, clears noisy matches on two facts, rescreens live merchants daily, and an agent drafts the reviewer's memo | `sanctions` `ofac` `ai-agent` |

### Next up

| Recipe | Folder | Tags |
|---|---|---|
| Refund agent with limits: acts alone or asks for approval, with an audit trail and evals | `payments/refund-agent` | `ai-agent` |
| Cross-border payout from Brazil to the US, through a stablecoin on a test network | `payouts/brazil-to-us` | `stablecoin` |
| Reconciliation exceptions agent: a ledger against the Stripe sandbox | `ledger/reconciliation-exceptions` | `ai-agent` `stripe` |
| An agent that pays for an API through x402, inside a budget | `payments/agent-pays-api` | `ai-agent` `x402` |

New recipes come out every two weeks. [Subscribe](https://paulofaulstich.com/fintech-cookbook/) to get them by email.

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
lib/cookbook/               shared ledger and fake data
recipes/_template/          copy this to start a recipe
recipes/<domain>/<name>/    one folder per recipe, grouped by business domain
```

## Safety

Nothing here moves real money. Recipes run on fake data, public sandboxes and test networks only.

## Contributing

Issues with a problem you would like to see as a recipe are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
