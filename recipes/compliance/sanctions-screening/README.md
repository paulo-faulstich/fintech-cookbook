# Sanctions screening for merchants

`compliance` · `sanctions` · `ofac` · `ai-agent`

Screen every new merchant and its owners against the OFAC SDN and UK Sanctions List, clear the noise on hard evidence, and rescreen live merchants every day the lists change.

```bash
make demo            # no network, no account
make update-lists    # downloads the real lists and shows what changed
```

![make demo after make update-lists, run on 7 December 2026](demo.gif)

_`make demo` after `make update-lists`, on the lists downloaded 7 December 2026. Without the download it runs on invented fixtures in the same format._

The story behind this recipe, in plain language: [The dog that tripped a sanctions check](https://fintech-cookbook.beehiiv.com/p/recipe-1-the-dog-that-tripped-a-sanctions-check).

## The problem

A payment platform cannot do business with the people and companies on government sanctions lists, so it compares names against those lists. The check runs when a business signs up to accept payments, as one step of KYB (know your business), and again whenever the lists change.

Names are a noisy signal. The two lists here hold more than 26,000 records in many spellings, and plenty of honest merchants share a word or a whole name with someone on them. One [2024 study](https://www.frontiersin.org/articles/10.3389/frai.2024.1374323/full) puts false alarms above 90% of alerts. In 2016 a bank held a man's payment to his dog walker because the memo named his dog, Dash, which looked too much like Daesh.

The usual answer is to send every match to a person. It is safe, and it means an honest business waits a day for its first sale when nothing is wrong. This recipe tests whether a better rule can cut the false alarms without letting a sanctioned applicant through. The other half of the job, rescreening merchants who are already live, is the part most teams do by hand or not at all.

## What it does

1. **Downloads the real lists.** It reads OFAC's SDN files (names, aliases and addresses, joined on their shared ID) and the UK Sanctions List, which since 28 January 2026 is the only source of UK designations. Everything is normalized into one shape and saved as a dated snapshot.
2. **Screens each application.** The business and every owner are matched by name, with accents, punctuation, legal suffixes and word order removed. Each match is then compared with two facts on file: country, and birth year (for a person) or year established (for a business). Dates are compared on the year, so a typo in the day cannot clear anyone.
3. **Decides.**
   - **Blocked:** a close match with nothing disagreeing.
   - **Cleared automatically, with the reason written down:** both facts disagree.
   - **Review:** anything else goes to a person.

   A merchant that is not approved cannot take a payment.
4. **Drafts the reviewer's memo.** For each name match in the queue, an agent writes what matches, what does not and what to check, then recommends clear or escalate. A person decides. Without an API key the memo comes from a template; with `ANTHROPIC_API_KEY` set, a Claude model writes it.
5. **Watches the lists.** `make update-lists` compares today's download with the last one and rescreens live merchants against only the new and changed records. A GitHub Action runs it every morning.
6. **Works on your file.** `make screen FILE=merchants.csv` writes `merchants.screened.csv` with each outcome and its reason. See `example-merchants.csv` for the columns.

The applicants are invented. The lists are real after `make update-lists`; before that, small invented files in the official formats stand in for them.

## The decision

**Clear a name match automatically only when two other facts disagree with the list record, and write down why.** Someone with the same name as a listed person, but a different country and birth year, is someone else. Harbor Trading Post, registered in the US in 2021, is not the listed Harbor Trading Company.

The alternative was the common default: every match goes to a person. It is safe, but most of what it sends is noise, and each one costs the merchant a day. Three rules keep the shortcut safe:

- **A missing fact never clears.** If the date of birth is blank, a person looks.
- **A fact the list does not have never clears.** Many list entries carry no birth year or founding year, so those matches always reach a person.
- **One differing fact is not enough.** The demo's Tidewater Imports has an owner with the same name and birth year as a listed person; only the country differs, so it goes to a person.

## How you would know it works

Measured on 200 invented applicants against the lists downloaded on 2026-12-07 (19,630 OFAC SDN records, 6,475 UK Sanctions List records). Most applicants carry ordinary names, which is where real-world noise comes from; some are planted namesakes and some are planted true matches.

| Metric | Definition | Every match to a person | Clear on two facts |
|---|---|---|---|
| Approved automatically | Applications approved with no human step | 138 | 177 |
| Sent to a person | Applications in the review queue | 57 | 18 |
| Median hours to first payment | Review time, if any, plus the merchant's own time to a first sale | 24 | 18 |
| Sanctioned approved (guardrail) | Planted true matches approved by the policy | `0` | `0` |

Clearing on two facts cuts the review queue by about two thirds, from 57 to 18, and the median time to first payment from 24 to 18 hours, with no sanctioned applicant approved. A review is assumed to take 26 hours, one business day. The guardrail is also a test: across 30 seeds, no planted true match is approved under either policy.

**The matcher, on hard cases.** `make eval` scores the name matcher on 50 labelled pairs, covering transliterations, word order, initials, legal suffixes and lookalike businesses. At the 0.80 threshold it catches 85% of true matches and raises a false alarm on 41% of the non-matches. At 0.90 it catches 70%, with 18% false alarms. That is the honest cost of using Python's `difflib`: the misses are mostly transliterations like Mohamed Aly and Muhammad Ali, and names with an extra or missing surname. A production matcher closes that gap, and this file is how you would prove it did.

## Limits

- **Matching.** It is `difflib` on normalized names. For production, look at [yente](https://www.opensanctions.org/docs/yente/) from OpenSanctions or Moov's [Watchman](https://github.com/moov-io/watchman), both open source with phonetic and transliteration-aware matching, then rerun `make eval` against them.
- **Lists.** Two lists only. A real program adds the ones its risk assessment requires, such as the UN and EU consolidated lists and the US Consolidated Screening List, and usually a PEP source.
- **Facts.** The two facts are only as good as the application. Production KYB verifies identity documents and the business registration before trusting them.
- **Ownership.** It screens the owners listed on the application; it does not trace who controls those owners.
- **Review.** The demo assumes the reviewer reaches the right answer.
- **Not compliance advice.** Your program's rules come from your compliance team and your sponsor bank.

## Files

| File | What it holds |
|---|---|
| `recipe.py` | The demo and the comparison of the two policies |
| `lists.py` | Download, parse and diff the OFAC and UK lists |
| `screening.py` | Name normalization, candidate search and scoring |
| `decide.py` | The onboarding decision and both policies |
| `agent.py` | The review agent: template by default, a Claude model with an API key |
| `monitor.py` | `make update-lists`: download, diff and rescreen live merchants |
| `screen.py` | `make screen`: your CSV in, outcomes out |
| `applications.py` | Reading your CSV, and the invented applicants |
| `evals/` | 50 labelled hard cases and the matcher evaluation |
| `fixtures/` | Invented files in the official formats, for tests and a first run |
| `tests/` | Tests, including the guardrail |
| `SKILL.md` | Instructions for an AI coding agent working on this recipe |

## Built with

Python 3.10+ standard library and the shared [`cookbook`](../../../lib/cookbook) ledger. Public data from the [OFAC Sanctions List Service](https://sanctionslist.ofac.treas.gov/Home/index.html) and the [UK Sanctions List](https://www.gov.uk/government/publications/the-uk-sanctions-list). The review agent can use the Anthropic API.
