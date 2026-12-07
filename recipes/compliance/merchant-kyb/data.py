"""Invented data. The watchlist below is shaped like OFAC SDN entries, but every name on it is made up.

A real integration screens against the OFAC SDN and Consolidated lists (and other lists your program
requires), refreshed daily. Nothing here is a real sanctioned party.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field


@dataclass(frozen=True)
class ListEntry:
    uid: str
    name: str
    kind: str  # "entity" or "individual"
    country: str
    born: str  # incorporation year for an entity, date of birth (YYYY-MM-DD) for an individual
    program: str
    aliases: tuple[str, ...] = ()


WATCHLIST = [
    ListEntry("WL-1001", "Harbor Trading Company LLC", "entity", "PA", "2014", "DEMO-A", ("Harbour Trading Co",)),
    ListEntry("WL-1002", "Northwind Maritime Ltd", "entity", "CY", "2011", "DEMO-A", ("Northwind Shipping",)),
    ListEntry("WL-1003", "Kestrel Capital Partners", "entity", "AE", "2017", "DEMO-B"),
    ListEntry("WL-1004", "Bluefin Logistics SA", "entity", "PA", "2009", "DEMO-B", ("Blue Fin Logistics",)),
    ListEntry("WL-2001", "Marek Volnov", "individual", "RU", "1971-03-14", "DEMO-A", ("Marek Volnoff",)),
    ListEntry("WL-2002", "Dalia Orsini Kade", "individual", "VE", "1968-11-02", "DEMO-C"),
    ListEntry("WL-2003", "Tomas Reyvald", "individual", "BY", "1980-06-21", "DEMO-B"),
    ListEntry("WL-2004", "Lin Haozhen", "individual", "KP", "1975-01-09", "DEMO-C"),
]


@dataclass(frozen=True)
class Owner:
    name: str
    country: str
    dob: str | None  # None when the applicant left it blank
    pct: int


@dataclass(frozen=True)
class Application:
    id: str
    business: str
    country: str
    incorporated: str | None
    mcc: str
    owners: tuple[Owner, ...]
    first_sale_hours: int  # how long this merchant takes to make its first sale once it is live
    truth: str = "clean"  # what a careful human would conclude: "clean" or "sanctioned"; for scoring only
    note: str = ""        # why this application is in the demo set
    tags: tuple[str, ...] = field(default=())


# The twelve applications the demo prints, chosen to show every path.
SHOWCASE = [
    Application("app_001", "Bluebird Bakery LLC", "US", "2019", "5462",
                (Owner("Ana Silva", "US", "1988-04-12", 100),), 6, note="clean"),
    Application("app_002", "Harbor Trading Post Inc", "US", "2021", "5947",
                (Owner("Ben Okafor", "US", "1990-09-30", 60), Owner("Carla Nguyen", "US", "1992-02-14", 40)), 20,
                note="name looks like a listed entity; country and year differ"),
    Application("app_003", "Harbour Trading Co", "PA", "2014", "5999",
                (Owner("Rafael Mendes", "PA", "1979-07-07", 100),), 12, truth="sanctioned",
                note="alias of a listed entity, same country and year"),
    Application("app_004", "Northside Bikes", "US", "2016", "5940",
                (Owner("Dev Patel", "US", "1985-05-19", 100),), 30, note="clean"),
    Application("app_005", "Lumen Hot Yoga LLC", "CA", "2020", "7997",
                (Owner("Marek Volnov", "CA", "1993-08-25", 100),), 18,
                note="owner has the same name as a listed person; country and birth date differ"),
    Application("app_006", "Kite Tutoring", "US", "2022", "8299",
                (Owner("Elena Rossi", "US", None, 100),), 48, note="owner birth date missing"),
    Application("app_007", "Juniper Florist", "US", "2018", "5992",
                (Owner("Tomas Reyvald", "BY", "1980-06-21", 100),), 10, truth="sanctioned",
                note="owner is a listed person"),
    Application("app_008", "Lucky Seven Online", "MT", "2023", "7995",
                (Owner("Gus Meyer", "MT", "1983-12-01", 100),), 4, note="high-risk business type (gambling)"),
    Application("app_009", "Northwind Marine Supply", "US", "2015", "5551",
                (Owner("Femi Costa", "US", "1987-03-03", 100),), 8,
                note="shares a word with a listed entity, below the match threshold"),
    Application("app_010", "Cedar Dental Group", "US", "2012", "8021",
                (Owner("Hana Kim", "US", "1976-10-10", 70), Owner("Ivan Lopez", "US", "1979-01-22", 30)), 72,
                note="clean"),
    Application("app_011", "Kestrel Capital Advisors", "US", None, "6211",
                (Owner("Jade Smith", "US", "1991-06-06", 100),), 24,
                note="incorporation year missing"),
    Application("app_012", "Tidewater Imports", "US", "2020", "5199",
                (Owner("Dalia Orsini Kade", "US", "1968-11-02", 100),), 16, truth="sanctioned",
                note="owner matches a listed person's name and birth date; only the country differs"),
]

_WORDS = ["Bright", "Maple", "Summit", "Copper", "River", "Oak", "Pioneer", "Cobalt", "Willow", "Granite",
          "Lantern", "Meadow", "Orbit", "Prairie", "Signal", "Tidal", "Vista", "Ember", "Hollow", "Quarry"]
_KINDS = [("Bakery", "5462"), ("Studio", "7997"), ("Repairs", "7699"), ("Books", "5942"), ("Cafe", "5814"),
          ("Florist", "5992"), ("Tutoring", "8299"), ("Pet Care", "0742"), ("Print Shop", "7338"), ("Clinic", "8011")]
_FIRST = ["Ana", "Ben", "Carla", "Dev", "Elena", "Femi", "Gus", "Hana", "Ivan", "Jade", "Kai", "Luz", "Mia", "Noah"]
_LAST = ["Silva", "Okafor", "Nguyen", "Smith", "Rossi", "Kim", "Costa", "Patel", "Meyer", "Lopez", "Ali", "Berg"]


def applications(n: int = 200, seed: int = 7) -> list[Application]:
    """The showcase plus generated applications: mostly clean, some lookalikes, a few true matches."""
    r = random.Random(seed)
    out = list(SHOWCASE)
    i = len(out)
    while len(out) < n:
        i += 1
        roll = r.random()
        word, (kind, mcc) = r.choice(_WORDS), r.choice(_KINDS)
        year = str(r.randint(2005, 2024))
        owner = Owner(f"{r.choice(_FIRST)} {r.choice(_LAST)}", "US", f"{r.randint(1960, 2000)}-0{r.randint(1, 9)}-1{r.randint(0, 9)}", 100)
        lag = r.choice([2, 4, 6, 8, 12, 18, 24, 36, 48, 72])
        if roll < 0.16:  # lookalike business name: shares the listed name's words, different country and year
            e = r.choice([w for w in WATCHLIST if w.kind == "entity"])
            name = e.name.replace("LLC", "Inc").replace("Ltd", "").replace("SA", "") + r.choice(["", " Group", " US"])
            out.append(Application(f"app_{i:03d}", name.strip(), "US", str(r.randint(2018, 2024)), mcc, (owner,), lag,
                                   tags=("lookalike",)))
        elif roll < 0.24:  # owner shares a listed person's name, different country and birth date
            p = r.choice([w for w in WATCHLIST if w.kind == "individual"])
            out.append(Application(f"app_{i:03d}", f"{word} {kind}", "US", year, mcc,
                                   (Owner(p.name, "US", f"{r.randint(1985, 2000)}-0{r.randint(1, 9)}-15", 100),), lag,
                                   tags=("lookalike",)))
        elif roll < 0.26:  # a real match hiding behind a spelling variant
            p = r.choice([w for w in WATCHLIST if w.kind == "individual"])
            variant = p.aliases[0] if p.aliases else p.name.replace("a", "e", 1)
            out.append(Application(f"app_{i:03d}", f"{word} {kind}", p.country, year, mcc,
                                   (Owner(variant, p.country, p.born, 100),), lag, truth="sanctioned", tags=("hit",)))
        elif roll < 0.30:  # missing data
            out.append(Application(f"app_{i:03d}", f"{word} {kind}", "US", year, mcc,
                                   (Owner(owner.name, "US", None, 100),), lag, tags=("missing",)))
        else:
            out.append(Application(f"app_{i:03d}", f"{word} {kind}", "US", year, mcc, (owner,), lag))
    return out
