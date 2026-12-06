"""A minimal double-entry ledger, in memory.

Rules it enforces:
- every entry balances: per currency, debits equal credits (lines sum to zero);
- amounts are integers in minor units;
- entries are never edited; a reversal is a new entry that mirrors the original;
- an idempotency key posts at most once, and a retry with the same key and the same lines returns the
  first entry, while the same key with different lines is refused.

Sign convention: a positive amount debits the account, a negative amount credits it. Balances are
sums of lines, so an asset account (cash) grows with debits and a liability (what we owe a merchant)
shows as a negative number; `balance(..., normal="credit")` flips it for display.
"""
from __future__ import annotations

import itertools
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone


class LedgerError(ValueError):
    pass


@dataclass(frozen=True)
class Line:
    account: str
    amount: int  # minor units; + debit, - credit
    currency: str = "USD"

    def __post_init__(self) -> None:
        if not isinstance(self.amount, int) or isinstance(self.amount, bool):
            raise LedgerError("amounts are integers in minor units")
        if self.amount == 0:
            raise LedgerError("a line of zero means nothing; leave it out")


@dataclass(frozen=True)
class Entry:
    id: str
    lines: tuple[Line, ...]
    memo: str = ""
    idempotency_key: str | None = None
    reverses: str | None = None
    metadata: dict = field(default_factory=dict)
    posted_at: str = ""


class Ledger:
    def __init__(self) -> None:
        self._entries: list[Entry] = []
        self._by_id: dict[str, Entry] = {}
        self._by_key: dict[str, Entry] = {}
        self._reversed: set[str] = set()
        self._seq = itertools.count(1)

    # ---- writing ----
    def post(self, lines: list[Line], memo: str = "", idempotency_key: str | None = None,
             metadata: dict | None = None, _reverses: str | None = None) -> Entry:
        lines = tuple(lines)
        if len(lines) < 2:
            raise LedgerError("an entry needs at least two lines")
        totals: dict[str, int] = defaultdict(int)
        for ln in lines:
            totals[ln.currency] += ln.amount
        unbalanced = {c: t for c, t in totals.items() if t != 0}
        if unbalanced:
            raise LedgerError(f"entry does not balance: {unbalanced}")

        if idempotency_key is not None and idempotency_key in self._by_key:
            first = self._by_key[idempotency_key]
            if first.lines != lines:
                raise LedgerError(f"idempotency key {idempotency_key!r} was used for different lines")
            return first

        entry = Entry(
            id=f"je_{next(self._seq):06d}",
            lines=lines,
            memo=memo,
            idempotency_key=idempotency_key,
            reverses=_reverses,
            metadata=dict(metadata or {}),
            posted_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        self._entries.append(entry)
        self._by_id[entry.id] = entry
        if idempotency_key is not None:
            self._by_key[idempotency_key] = entry
        return entry

    def transfer(self, debit: str, credit: str, amount: int, currency: str = "USD", **kw) -> Entry:
        """Shorthand for a two-line entry: `amount` moves into `debit` out of `credit`."""
        if amount <= 0:
            raise LedgerError("transfer amount must be positive")
        return self.post([Line(debit, amount, currency), Line(credit, -amount, currency)], **kw)

    def reverse(self, entry_id: str, memo: str = "") -> Entry:
        original = self._by_id.get(entry_id)
        if original is None:
            raise LedgerError(f"no entry {entry_id}")
        if original.reverses is not None:
            raise LedgerError("a reversal cannot be reversed; post a new entry instead")
        if entry_id in self._reversed:
            raise LedgerError(f"{entry_id} is already reversed")
        mirrored = [Line(ln.account, -ln.amount, ln.currency) for ln in original.lines]
        rev = self.post(mirrored, memo=memo or f"reversal of {entry_id}", _reverses=entry_id)
        self._reversed.add(entry_id)
        return rev

    # ---- reading ----
    def balance(self, account: str, currency: str = "USD", normal: str = "debit") -> int:
        total = sum(ln.amount for e in self._entries for ln in e.lines if ln.account == account and ln.currency == currency)
        return total if normal == "debit" else -total

    def balances(self, currency: str = "USD") -> dict[str, int]:
        out: dict[str, int] = defaultdict(int)
        for e in self._entries:
            for ln in e.lines:
                if ln.currency == currency:
                    out[ln.account] += ln.amount
        return dict(out)

    def entries(self, account: str | None = None) -> list[Entry]:
        if account is None:
            return list(self._entries)
        return [e for e in self._entries if any(ln.account == account for ln in e.lines)]

    def get(self, entry_id: str) -> Entry:
        return self._by_id[entry_id]

    def check(self) -> None:
        """Every currency nets to zero across the whole ledger. Raises if not."""
        totals: dict[str, int] = defaultdict(int)
        for e in self._entries:
            for ln in e.lines:
                totals[ln.currency] += ln.amount
        bad = {c: t for c, t in totals.items() if t}
        if bad:
            raise LedgerError(f"ledger does not net to zero: {bad}")
