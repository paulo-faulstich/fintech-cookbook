"""Amounts are integers in minor units (cents for USD). Never floats."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN

# Minor units per currency. Extend as recipes need more.
EXPONENT = {"USD": 2, "BRL": 2, "EUR": 2, "USDC": 6, "JPY": 0}


def exponent(currency: str) -> int:
    try:
        return EXPONENT[currency]
    except KeyError:
        raise ValueError(f"unknown currency {currency!r}") from None


def parse_amount(text: str | int | Decimal, currency: str) -> int:
    """'12.34' USD -> 1234. Refuses more decimals than the currency has."""
    d = Decimal(str(text))
    scaled = d * (Decimal(10) ** exponent(currency))
    if scaled != scaled.to_integral_value():
        raise ValueError(f"{text} has more decimals than {currency} allows")
    return int(scaled)


def format_amount(minor: int, currency: str) -> str:
    e = exponent(currency)
    d = (Decimal(minor) / (Decimal(10) ** e)).quantize(Decimal(1).scaleb(-e), rounding=ROUND_HALF_EVEN)
    return f"{d:,.{e}f} {currency}"


@dataclass(frozen=True)
class Money:
    minor: int
    currency: str

    def __post_init__(self) -> None:
        if not isinstance(self.minor, int) or isinstance(self.minor, bool):
            raise TypeError("Money.minor must be an int in minor units")
        exponent(self.currency)

    def __str__(self) -> str:
        return format_amount(self.minor, self.currency)
