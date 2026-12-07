"""Download, parse and diff the official sanctions lists. Standard library only.

Sources (both public and free):
- OFAC SDN list, US Treasury: SDN.CSV (names), ALT.CSV (aliases), ADD.CSV (addresses). The three files
  link on the first column (ent_num). Using SDN.CSV alone misses most aliases and countries.
- UK Sanctions List, FCDO: one CSV, one row per name; rows sharing a Unique ID are one designation.
  Since 28 January 2026 it is the only source of UK designations (the OFSI Consolidated List closed).

Everything is normalized to `Record`, saved as one JSON snapshot per day under data/lists/, and the
newest two snapshots are compared to show what was added and removed.
"""
from __future__ import annotations

import csv
import io
import json
import re
import ssl
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
DATA = HERE / "data" / "lists"
FIXTURES = HERE / "fixtures"

OFAC_BASE = "https://sanctionslistservice.ofac.treas.gov/api/PublicationPreview/exports/"
OFAC_FILES = {"sdn": "SDN.CSV", "alt": "ALT.CSV", "add": "ADD.CSV"}
UK_URL = "https://sanctionslist.fcdo.gov.uk/docs/UK-Sanctions-List.csv"

MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


@dataclass
class Record:
    uid: str                      # "ofac:36" or "uk:RUS0001"
    source: str                   # "OFAC SDN" or "UK Sanctions List"
    kind: str                     # "individual" or "entity" (vessels and aircraft count as entities)
    name: str
    aliases: list[str] = field(default_factory=list)
    countries: list[str] = field(default_factory=list)   # lowercase country names
    born: list[str] = field(default_factory=list)        # "YYYY-MM-DD" or "YYYY", individuals only
    established: list[str] = field(default_factory=list) # "YYYY", entities only, when the list has it
    programs: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- dates

def parse_dates(text: str) -> list[str]:
    """'14 Mar 1971', '1971', 'circa 1960', '14/03/1971', '00/00/1971' -> ['1971-03-14'] or ['1971']."""
    out = []
    for d, m, y in re.findall(r"\b(\d{1,2}) ([A-Za-z]{3})[a-z]* (\d{4})\b", text):
        if m.lower()[:3] in MONTHS:
            out.append(f"{y}-{MONTHS[m.lower()[:3]]:02d}-{int(d):02d}")
    for d, m, y in re.findall(r"\b(\d{2})/(\d{2})/(\d{4})\b", text):
        out.append(y if d == "00" or m == "00" else f"{y}-{m}-{d}")
    if not out:
        out = re.findall(r"\b(1[89]\d{2}|20\d{2})\b", text)
    return sorted(set(out))


# ---------------------------------------------------------------- OFAC

def _ofac_null(v: str) -> str:
    v = (v or "").strip()
    return "" if v in ("-0-", "-0- ") else v


def parse_ofac(sdn: str, alt: str, add: str) -> list[Record]:
    recs: dict[str, Record] = {}
    for row in csv.reader(io.StringIO(sdn)):
        if len(row) < 12 or not row[0].strip().isdigit():
            continue
        ent, name, typ, program, remarks = row[0].strip(), _ofac_null(row[1]), _ofac_null(row[2]).lower(), _ofac_null(row[3]), _ofac_null(row[11])
        kind = "individual" if typ == "individual" else "entity"
        r = Record(f"ofac:{ent}", "OFAC SDN", kind, name, programs=[p.strip() for p in re.split(r"[;\]\[]", program) if p.strip()])
        for m in re.finditer(r"\bDOB ([^;]+)", remarks):
            r.born += parse_dates(m.group(1))
        for m in re.finditer(r"\b(?:nationality|citizen) ([A-Za-z ,.'-]+?)(?:[;.]|$)", remarks):
            r.countries.append(m.group(1).strip().lower())
        for m in re.finditer(r"Organization Established Date ([^;]+)", remarks):
            r.established += [d[:4] for d in parse_dates(m.group(1))]
        recs[ent] = r
    for row in csv.reader(io.StringIO(alt)):
        if len(row) >= 4 and row[0].strip() in recs and _ofac_null(row[3]):
            recs[row[0].strip()].aliases.append(_ofac_null(row[3]))
    for row in csv.reader(io.StringIO(add)):
        if len(row) >= 5 and row[0].strip() in recs and _ofac_null(row[4]):
            recs[row[0].strip()].countries.append(_ofac_null(row[4]).lower())
    return [_tidy(r) for r in recs.values()]


# ---------------------------------------------------------------- UK

def _col(header: list[str], *needles: str) -> int | None:
    """Index of the first column whose heading contains every needle (case-insensitive)."""
    for i, h in enumerate(header):
        if all(n.lower() in h.lower() for n in needles):
            return i
    return None


def parse_uk(text: str) -> list[Record]:
    rows = list(csv.reader(io.StringIO(text)))
    start = next((i for i, r in enumerate(rows) if any("unique id" in c.lower() for c in r)), None)
    if start is None:
        raise ValueError("UK list: no header row with 'Unique ID'; the file format may have changed")
    h = rows[start]
    c = {
        "uid": _col(h, "unique id"), "name6": _col(h, "name 6"), "type": _col(h, "name type"),
        "kind": _col(h, "individual") if _col(h, "individual") is not None else _col(h, "entity"),
        "regime": _col(h, "regime"), "dob": _col(h, "d.o.b") if _col(h, "d.o.b") is not None else _col(h, "birth"),
        "nat": _col(h, "nationalit"), "country": _col(h, "address", "country"),
    }
    names = [_col(h, f"name {i}") for i in range(1, 6)]
    if c["uid"] is None or c["name6"] is None:
        raise ValueError(f"UK list: expected columns not found in header: {h[:12]}")

    def get(row, key):
        i = c.get(key)
        return row[i].strip() if i is not None and i < len(row) else ""

    recs: dict[str, Record] = {}
    for row in rows[start + 1:]:
        uid = get(row, "uid")
        if not uid:
            continue
        full = " ".join(p for p in [*(row[i].strip() for i in names if i is not None and i < len(row)), get(row, "name6")] if p)
        if not full:
            continue
        kind = "individual" if get(row, "kind").lower().startswith("individual") else "entity"
        r = recs.get(uid)
        if r is None:
            r = recs[uid] = Record(f"uk:{uid}", "UK Sanctions List", kind, full)
        if "primary" in get(row, "type").lower() and r.name != full:
            r.aliases.append(r.name); r.name = full
        elif full != r.name:
            r.aliases.append(full)
        if kind == "individual":
            r.born += parse_dates(get(row, "dob"))
        for v in (get(row, "nat"), get(row, "country")):
            r.countries += [p.strip().lower() for p in re.split(r"[;,(]|\)", v) if p.strip() and not p.strip()[0].isdigit()]
        if get(row, "regime"):
            r.programs.append(get(row, "regime"))
    return [_tidy(r) for r in recs.values()]


def _tidy(r: Record) -> Record:
    for f in ("aliases", "countries", "born", "established", "programs"):
        setattr(r, f, sorted(set(x for x in getattr(r, f) if x and x != r.name)))
    return r


# ---------------------------------------------------------------- download, snapshots, diff

def _fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "fintech-cookbook/1.0 (sanctions-screening recipe)"})
    with urllib.request.urlopen(req, timeout=120, context=ssl.create_default_context()) as resp:
        return resp.read().decode("utf-8-sig", errors="replace")


def download() -> list[Record]:
    ofac = {k: _fetch(OFAC_BASE + f) for k, f in OFAC_FILES.items()}
    return parse_ofac(ofac["sdn"], ofac["alt"], ofac["add"]) + parse_uk(_fetch(UK_URL))


def from_fixtures() -> list[Record]:
    """Small invented files in the official formats, for tests and for a first run with no download."""
    read = lambda n: (FIXTURES / n).read_text(encoding="utf-8")
    return parse_ofac(read("SDN.CSV"), read("ALT.CSV"), read("ADD.CSV")) + parse_uk(read("UK-Sanctions-List.csv"))


def save_snapshot(records: list[Record], day: str | None = None) -> Path:
    DATA.mkdir(parents=True, exist_ok=True)
    path = DATA / f"{day or date.today().isoformat()}.json"
    path.write_text(json.dumps([asdict(r) for r in records]), encoding="utf-8")
    return path


def snapshots() -> list[Path]:
    return sorted(DATA.glob("*.json")) if DATA.exists() else []


def load(path: Path) -> list[Record]:
    return [Record(**d) for d in json.loads(path.read_text(encoding="utf-8"))]


def latest() -> tuple[list[Record], str]:
    """The newest downloaded snapshot, or the fixtures if nothing was downloaded yet."""
    snaps = snapshots()
    if snaps:
        return load(snaps[-1]), f"{snaps[-1].stem} download ({', '.join(sorted({r.source for r in load(snaps[-1])}))})"
    return from_fixtures(), "invented fixtures; run `make update-lists` for the real lists"


def diff(old: list[Record], new: list[Record]) -> tuple[list[Record], list[Record], list[Record]]:
    """Added, removed, and changed (same id, different names, aliases or facts)."""
    a, b = {r.uid: r for r in old}, {r.uid: r for r in new}
    added = [b[u] for u in sorted(b.keys() - a.keys())]
    removed = [a[u] for u in sorted(a.keys() - b.keys())]
    changed = [b[u] for u in sorted(a.keys() & b.keys()) if asdict(a[u]) != asdict(b[u])]
    return added, removed, changed
