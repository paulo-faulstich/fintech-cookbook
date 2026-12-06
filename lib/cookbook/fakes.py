"""Deterministic fake data, so a demo prints the same thing every run. Everything here is invented."""
from __future__ import annotations

import random
from dataclasses import dataclass

MERCHANT_NAMES = ["Harbor Climbing", "Pulse Dance Studio", "Lumen Hot Yoga", "Northside Bikes", "Paperline Office Supply",
                  "Bluebird Bakery", "Cedar Dental", "Atlas Coworking", "Kite Tutoring", "Juniper Florist"]
FIRST = ["Ana", "Ben", "Carla", "Dev", "Elena", "Femi", "Gus", "Hana", "Ivan", "Jade", "Kai", "Luz"]
LAST = ["Silva", "Okafor", "Nguyen", "Smith", "Rossi", "Kim", "Costa", "Patel", "Meyer", "Lopez"]
COUNTRIES = ["US", "US", "US", "BR", "MX", "CA", "GB"]


@dataclass(frozen=True)
class Merchant:
    id: str
    name: str
    country: str
    mcc: str


@dataclass(frozen=True)
class Customer:
    id: str
    name: str
    email: str
    country: str


@dataclass(frozen=True)
class Payment:
    id: str
    merchant_id: str
    customer_id: str
    amount: int  # minor units
    currency: str
    created_at: str


class Fakes:
    def __init__(self, seed: int = 7) -> None:
        self.r = random.Random(seed)

    def merchants(self, n: int = 5) -> list[Merchant]:
        names = self.r.sample(MERCHANT_NAMES, k=min(n, len(MERCHANT_NAMES)))
        return [Merchant(f"mer_{i:03d}", name, self.r.choice(COUNTRIES), self.r.choice(["7997", "5999", "8299", "5992"]))
                for i, name in enumerate(names, 1)]

    def customers(self, n: int = 10) -> list[Customer]:
        out = []
        for i in range(1, n + 1):
            f, l = self.r.choice(FIRST), self.r.choice(LAST)
            out.append(Customer(f"cus_{i:03d}", f"{f} {l}", f"{f.lower()}.{l.lower()}{i}@example.com", self.r.choice(COUNTRIES)))
        return out

    def payments(self, merchants: list[Merchant], customers: list[Customer], n: int = 20, currency: str = "USD",
                 start: str = "2026-12-01") -> list[Payment]:
        out = []
        for i in range(1, n + 1):
            day = 1 + (i - 1) * 28 // max(n, 1)
            out.append(Payment(
                id=f"pay_{i:04d}",
                merchant_id=self.r.choice(merchants).id,
                customer_id=self.r.choice(customers).id,
                amount=self.r.choice([1500, 2500, 4000, 6500, 8900, 12000, 24900]),
                currency=currency,
                created_at=f"{start[:8]}{day:02d}T{self.r.randint(8, 21):02d}:{self.r.randint(0, 59):02d}:00Z",
            ))
        return out
