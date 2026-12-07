"""`make eval`: how the name matcher does on hard cases a person labelled, at the two thresholds the policy uses.

Every name in hard_cases.csv is invented or deliberately generic. Bring your own: add rows with your
matcher's misses and false alarms, and keep the file as your regression set.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from screening import similarity  # noqa: E402

CASES = Path(__file__).parent / "hard_cases.csv"


def evaluate(threshold: float) -> dict:
    tp = fp = fn = tn = 0
    misses, alarms = [], []
    for row in csv.DictReader(open(CASES, encoding="utf-8")):
        hit = similarity(row["query"], row["listed"]) >= threshold
        if row["label"] == "match":
            tp += hit; fn += not hit
            if not hit: misses.append(row)
        else:
            fp += hit; tn += not hit
            if hit: alarms.append(row)
    return {"threshold": threshold, "recall": tp / (tp + fn), "false_alarm_rate": fp / (fp + tn),
            "misses": misses, "alarms": alarms, "cases": tp + fp + fn + tn}


if __name__ == "__main__":
    for t in (0.80, 0.90):
        r = evaluate(t)
        print(f"threshold {t:.2f}: catches {r['recall']:.0%} of true matches, "
              f"false alarm on {r['false_alarm_rate']:.0%} of non-matches ({r['cases']} cases)")
        for m in r["misses"]:
            print(f"   missed:      {m['query']!r} vs {m['listed']!r} ({m['why']})")
        for a in r["alarms"]:
            print(f"   false alarm: {a['query']!r} vs {a['listed']!r} ({a['why']})")
