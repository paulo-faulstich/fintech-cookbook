"""`make update-lists`: download today's lists, show what changed, and rescreen merchants already live.

Merchants already approved are read from data/merchants.csv (same columns as `make screen`). If that file
does not exist yet, the demo's approved merchants are used. Only new and changed list records are checked,
so a daily run is fast even with thousands of merchants.
"""
from __future__ import annotations

import sys
from pathlib import Path

import lists
from agent import memo
from applications import SHOWCASE, read_csv
from decide import decide
from screening import Screener

MERCHANTS = Path(__file__).parent / "data" / "merchants.csv"


def rescreen(merchants, records):
    """Merchants that now match something in `records` and need a person."""
    screener = Screener(records)
    for app in merchants:
        d = decide(app, screener)
        if d.outcome == "blocked" or d.matches:  # only new name matches; missing data was handled at onboarding
            yield app, d


def main(offline: bool = False) -> int:
    before = lists.snapshots()
    previous = (before[-1].stem, lists.load(before[-1])) if before else None
    records = lists.from_fixtures() if offline else lists.download()
    path = lists.save_snapshot(records)
    by_source = {}
    for r in records:
        by_source[r.source] = by_source.get(r.source, 0) + 1
    print(f"Saved {path.name}: " + ", ".join(f"{n:,} from {s}" for s, n in sorted(by_source.items())))

    if previous is None:
        print("First download: nothing to compare yet. Run again tomorrow to see the changes.")
        return 0
    added, removed, changed = lists.diff(previous[1], records)
    print(f"Since the {previous[0]} download: {len(added)} added, {len(removed)} removed, {len(changed)} changed")
    for r in (added + changed)[:20]:
        print(f"  + {r.source} {r.uid}: {r.name}")

    merchants = read_csv(MERCHANTS) if MERCHANTS.exists() else [a for a in SHOWCASE]
    alerts = list(rescreen(merchants, added + changed))
    print(f"\nRescreened {len(merchants)} live merchants against the new and changed records: {len(alerts)} need a person")
    for app, d in alerts:
        m, by = memo(app, d)
        print(f"  {d.outcome.upper()} {app.business}: " + "; ".join(d.reasons))
        print(f"    agent ({by}) recommends {m['recommendation'].upper()}: {m['memo']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(offline="--offline" in sys.argv))
