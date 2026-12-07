"""`make screen FILE=merchants.csv`: screen your own file and write FILE.screened.csv next to it."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

from applications import read_csv
from decide import decide
from lists import latest
from screening import Screener


def main(path: str) -> Path:
    records, label = latest()
    screener = Screener(records)
    apps = read_csv(path)
    out = Path(path).with_suffix(".screened.csv")
    counts = {}
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "business", "outcome", "reasons", "cleared automatically"])
        for a in apps:
            d = decide(a, screener)
            counts[d.outcome] = counts.get(d.outcome, 0) + 1
            w.writerow([a.id, a.business, d.outcome, " | ".join(d.reasons), " | ".join(d.cleared)])
    print(f"Screened {len(apps)} applications against {len(records):,} records ({label}): "
          + ", ".join(f"{v} {k}" for k, v in sorted(counts.items())))
    print(f"Wrote {out}")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("usage: make screen FILE=path/to/merchants.csv")
    main(sys.argv[1])
