"""Merchant applications: read your own CSV, or generate invented ones for the demo.

CSV columns (one row per owner; repeat the business columns for a second owner):
id,business,country,established,mcc,owner_name,owner_country,owner_dob,owner_pct
Countries are names ("United States"), dates are YYYY-MM-DD and years YYYY.
"""
from __future__ import annotations

import csv
import random
from dataclasses import dataclass, field
from pathlib import Path

from lists import Record


@dataclass(frozen=True)
class Owner:
    name: str
    country: str
    dob: str | None
    pct: int


@dataclass(frozen=True)
class Application:
    id: str
    business: str
    country: str
    established: str | None
    mcc: str
    owners: tuple[Owner, ...]
    first_sale_hours: int = 12      # demo only: how long the merchant takes to make its first sale once live
    truth: str = "clean"            # demo only: "clean" or "sanctioned", known because we planted it
    note: str = ""
    tags: tuple[str, ...] = field(default=())


def read_csv(path: str | Path) -> list[Application]:
    rows: dict[str, list[dict]] = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rows.setdefault(row["id"].strip(), []).append(row)
    out = []
    for aid, rs in rows.items():
        r0 = rs[0]
        owners = tuple(Owner(r["owner_name"].strip(), r.get("owner_country", "").strip(),
                             (r.get("owner_dob") or "").strip() or None, int(r.get("owner_pct") or 0)) for r in rs if r.get("owner_name"))
        out.append(Application(aid, r0["business"].strip(), r0.get("country", "").strip(),
                               (r0.get("established") or "").strip() or None, (r0.get("mcc") or "").strip(), owners))
    return out


SHOWCASE = [
    Application("app_001", "Bluebird Bakery LLC", "United States", "2019", "5462",
                (Owner("Ana Silva", "United States", "1988-04-12", 100),), 6, note="clean"),
    Application("app_004", "Northside Bikes", "United States", "2016", "5940",
                (Owner("Dev Patel", "United States", "1985-05-19", 100),), 30, note="clean"),
    Application("app_006", "Kite Tutoring", "United States", "2022", "8299",
                (Owner("Elena Rossi", "United States", None, 100),), 48, note="owner birth date missing"),
    Application("app_008", "Lucky Seven Online", "Malta", "2023", "7995",
                (Owner("Gus Meyer", "Malta", "1983-12-01", 100),), 4, note="high-risk business type"),
    Application("app_010", "Cedar Dental Group", "United States", "2012", "8021",
                (Owner("Hana Kim", "United States", "1976-10-10", 70), Owner("Ivan Lopez", "United States", "1979-01-22", 30)), 72,
                note="clean"),
]

FIRST = ["Ana", "Ben", "Carla", "Dev", "Elena", "Femi", "Gus", "Hana", "Ivan", "Jade", "Kai", "Luz", "Mia", "Noah",
         "Mohammed", "Wei", "Juan", "Olga", "Ali", "Fatima", "Sergei", "Maria", "Jose", "Li", "Ahmed", "Nikolai"]
LAST = ["Silva", "Okafor", "Nguyen", "Smith", "Rossi", "Kim", "Costa", "Patel", "Meyer", "Lopez", "Ali", "Berg",
        "Hassan", "Zhang", "Garcia", "Ivanov", "Rahman", "Chen", "Hernandez", "Petrov", "Khan", "Wang", "Popov"]
WORDS = ["Bright", "Maple", "Summit", "Copper", "River", "Oak", "Pioneer", "Cobalt", "Willow", "Granite",
         "Lantern", "Meadow", "Orbit", "Prairie", "Signal", "Tidal", "Vista", "Ember", "Hollow", "Quarry"]
KINDS = [("Bakery", "5462"), ("Studio", "7997"), ("Repairs", "7699"), ("Books", "5942"), ("Cafe", "5814"),
         ("Florist", "5992"), ("Tutoring", "8299"), ("Pet Care", "0742"), ("Print Shop", "7338"), ("Clinic", "8011")]
LAGS = [2, 4, 6, 8, 12, 18, 24, 36, 48, 72]


def _other_year(r: random.Random, avoid: list[str]) -> str:
    years = {a[:4] for a in avoid}
    while True:
        y = str(r.randint(1955, 2001))
        if y not in years:
            return y


def _show_name(n: str) -> str:
    """'VOLNOV, Marek' -> 'Marek Volnov'; 'HARBOR TRADING CO' -> 'Harbor Trading Co'."""
    if "," in n:
        last, first = n.split(",", 1)
        n = f"{first.strip()} {last.strip()}"
    return " ".join(w.capitalize() if w.isupper() else w for w in n.split())


def planted(records: list[Record], seed: int = 7) -> list[Application]:
    """Applications built from real list records: a true match, a namesake, and a one-fact namesake."""
    r = random.Random(seed)
    people = [x for x in records if x.kind == "individual" and x.born and x.countries]
    firms = [x for x in records if x.kind == "entity" and x.established and x.countries]
    out = []
    if people:
        p = r.choice(people)
        hit = Owner(_show_name(p.name), p.countries[0].title(), p.born[0] if len(p.born[0]) == 10 else p.born[0] + "-01-01", 100)
        out.append(Application("app_003", "Juniper Florist", hit.country, "2020", "5992", (hit,), 10, truth="sanctioned",
                               note=f"owner planted from {p.uid}: same name, country and birth date"))
        twin = Owner(_show_name(p.name), "United States", f"{_other_year(r, p.born)}-06-15", 100)
        out.append(Application("app_005", "Lumen Hot Yoga", "United States", "2020", "7997", (twin,), 18,
                               note=f"namesake of {p.uid}: different country and birth year"))
        half = Owner(_show_name(p.name), "United States", hit.dob, 100)
        out.append(Application("app_012", "Tidewater Imports", "United States", "2020", "5199", (half,), 16, truth="sanctioned",
                               note=f"owner shares name and birth date with {p.uid}; only the country differs"))
    if firms:
        f = r.choice(firms)
        out.append(Application("app_002", f"{_show_name(f.name)}", "United States", str(int(f.established[0][:4]) + 7), "5947",
                               (Owner("Ben Okafor", "United States", "1990-09-30", 100),), 20,
                               note=f"business with the same name as {f.uid}; different country and year"))
    return out


def generated(records: list[Record], n: int = 200, seed: int = 7) -> list[Application]:
    """Invented applicants: mostly ordinary names (which can collide with the real lists), plus planted cases."""
    r = random.Random(seed)
    people = [x for x in records if x.kind == "individual" and x.born and x.countries]
    out: list[Application] = []
    while len(out) < n:
        i = len(out) + 100
        word, (kind, mcc) = r.choice(WORDS), r.choice(KINDS)
        biz, year, lag = f"{word} {kind}", str(r.randint(2005, 2024)), r.choice(LAGS)
        dob = f"{r.randint(1960, 2000)}-{r.randint(1, 12):02d}-{r.randint(1, 28):02d}"
        roll = r.random()
        if roll < 0.06 and people:   # namesake of a listed person: same name, different country and birth year
            p = r.choice(people)
            o = Owner(_show_name(p.name), "United States", f"{_other_year(r, p.born)}-03-03", 100)
            out.append(Application(f"app_{i}", biz, "United States", year, mcc, (o,), lag, tags=("namesake",)))
        elif roll < 0.08 and people:  # a listed person, spelled a little differently, with the real facts
            p = r.choice(people)
            nm = _show_name(r.choice([p.name, *p.aliases]))
            o = Owner(nm, p.countries[0].title(), p.born[0] if len(p.born[0]) == 10 else p.born[0] + "-01-01", 100)
            out.append(Application(f"app_{i}", biz, o.country, year, mcc, (o,), lag, truth="sanctioned", tags=("hit",)))
        elif roll < 0.11:            # missing birth date
            o = Owner(f"{r.choice(FIRST)} {r.choice(LAST)}", "United States", None, 100)
            out.append(Application(f"app_{i}", biz, "United States", year, mcc, (o,), lag, tags=("missing",)))
        else:                        # ordinary applicant
            o = Owner(f"{r.choice(FIRST)} {r.choice(LAST)}", "United States", dob, 100)
            out.append(Application(f"app_{i}", biz, "United States", year, mcc, (o,), lag))
    return out
