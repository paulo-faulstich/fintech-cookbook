# Merchant onboarding with sanctions screening

`compliance` · `sanctions` · `onboarding`

A platform that lets merchants take payments screens every new business and its owners against a sanctions list, and gets clean merchants live the same day.

```bash
make demo
```

<!-- GIF of the demo goes here. -->

## The problem

A payment platform cannot let a sanctioned business or person take payments through it, so every merchant and every owner gets screened before going live. Name screening is noisy: the list has thousands of names, and plenty of honest merchants share a word or a whole name with someone on it. The usual answer is to send every possible match to a person. That is safe, and it is also why a bakery waits a day or more for its first sale. Every day a merchant waits is a day they could spend signing up somewhere else.

## What it does

1. Twelve applications come in, each with the business and its owners. All of it is invented, and so is the watchlist, which is shaped like the OFAC SDN list.
2. Each application is checked for a complete file (owners, birth dates, incorporation year) and a high-risk business type, such as gambling.
3. The business and every owner are screened by name. Names are normalized first: accents, punctuation and legal suffixes like LLC are dropped, and word order is ignored.
4. Each name match is compared with two other facts on file: the country, and the birth date (for a person) or incorporation year (for a business).
5. The outcome is one of three:
   - **blocked**: a close name match with nothing on file disagreeing;
   - **review**: a person decides;
   - **approved**: the merchant can take payments.

   Payments from a merchant that is not approved are refused.
6. The demo then runs the same 200 applications through two policies and compares them.

## The decision

**Clear a name match automatically when two other facts disagree with the list entry, and write down why.** A merchant called Harbor Trading Post, registered in the US in 2021, is not the listed Harbor Trading Company registered in Panama in 2014. Someone with the same name as a listed person, but a different country and birth date, is someone else.

The alternative was to send every match to a person. It is the common default and it is safe, but most of what it sends is noise, and every one costs the merchant a day. Two rules keep the shortcut safe:

- **A missing fact never clears anything.** If the birth date is blank, a person looks.
- **One differing fact is not enough.** The demo's Tidewater Imports has an owner with the same name and birth date as a listed person; only the country differs, so it goes to a person.

## How you would know it works

Measured on 200 generated applications, 6 of them planted sanctioned parties.

| Metric | Definition | Every match to a person | Clear on two facts |
|---|---|---|---|
| Approved automatically | Applications approved with no human step | 129 | 183 |
| Sent to a person | Applications in the review queue | 65 | 11 |
| Median hours to first payment | Review time, if any, plus the merchant's own time to a first sale | 30 | 18 |
| Sanctioned merchants approved (guardrail) | Planted sanctioned parties approved by the policy | 0 | 0 |

A review is assumed to take 26 hours, one business day. The guardrail is also a test: across 50 random seeds, no planted sanctioned party is ever approved under either policy.

## Limits

- The watchlist is invented and has 8 entries. A real program screens the OFAC SDN and Consolidated lists, and others its risk assessment requires, refreshed daily, and rescreens existing merchants when the list changes.
- The two facts are only as good as the application. If someone lies about both country and birth date, this clears them. That is why production KYB verifies identity documents and the business registration before trusting those facts.
- Name similarity uses Python's `difflib`. Real screening adds transliteration, phonetic matching and nicknames.
- The reviewer is assumed to always reach the right answer.
- This is a product recipe, not compliance advice. Your program's rules come from your compliance team and your sponsor bank.

## Files

| File | What it holds |
|---|---|
| `recipe.py` | The demo and the comparison of the two policies |
| `kyb.py` | The onboarding decision and both policies |
| `screening.py` | Name normalization and matching |
| `data.py` | The invented watchlist and applications |
| `tests/` | Tests, including the guardrail across 50 seeds |
| `SKILL.md` | Instructions for an AI coding agent working on this recipe |

## Built with

Python 3.10+ standard library and the shared [`cookbook`](../../../lib/cookbook) ledger. No API keys.
