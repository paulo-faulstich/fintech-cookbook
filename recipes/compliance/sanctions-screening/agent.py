"""The review agent: for an application a person must review, it drafts the memo. A person decides.

Without ANTHROPIC_API_KEY the memo is written from a fixed template, so the demo needs no account and prints
the same thing every run. With the key set, the same facts go to a Claude model, which writes the memo and
recommends "clear" or "escalate". The recommendation never changes the outcome on its own.
"""
from __future__ import annotations

import json
import os
import urllib.request

from decide import Decision, describe

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")

PROMPT = """You help a sanctions analyst at a payments company review a merchant application.
You see the application and the possible matches the screening found, with which facts agree.
Write a short memo: what matches, what does not, and what the analyst should check before deciding.
Then recommend "clear" or "escalate". You do not decide; a person does.
Rules: rely only on the facts given. A matching name alone is not a match. A matching name plus a matching
date of birth or country is serious. Missing facts are a reason to ask for them, not to clear.
Reply as JSON: {"recommendation": "clear" | "escalate", "memo": "..."}"""


def _facts(app, d: Decision) -> dict:
    return {
        "business": app.business, "country": app.country, "established": app.established,
        "owners": [{"name": o.name, "country": o.country, "dob": o.dob, "pct": o.pct} for o in app.owners],
        "reasons_for_review": d.reasons,
        "possible_matches": [{
            "who": who, "list": m.record.source, "id": m.record.uid, "listed_name": m.record.name,
            "aliases": m.record.aliases[:5], "listed_countries": m.record.countries, "listed_dob": m.record.born,
            "listed_established": m.record.established, "programs": m.record.programs, "name_score": m.score,
            "country": m.country, "date": m.born} for who, m in d.matches],
    }


def scripted(app, d: Decision) -> dict:
    lines, serious = [], False
    for who, m in d.matches:
        label = {"country": "country", "born": "date of birth" if m.record.kind == "individual" else "year established"}
        agree = [label[f] for f in ("country", "born") if getattr(m, f) == "agree"]
        gaps = [label[f] + (" (not on the list)" if getattr(m, f) == "unknown" else " (not on the application)")
                for f in ("country", "born") if getattr(m, f) in ("missing", "unknown")]
        differ = [label[f] for f in ("country", "born") if getattr(m, f) == "disagree"]
        serious |= bool(agree)
        parts = [f"{describe(who, m)}."]
        if agree: parts.append(f"Agrees on: {', '.join(agree)}.")
        if differ: parts.append(f"Differs on: {', '.join(differ)}.")
        if gaps: parts.append(f"Cannot compare: {', '.join(gaps)}.")
        lines.append(" ".join(parts))
    ask = "Escalate to compliance: a name plus another fact matches." if serious else \
          "Ask the applicant for the missing facts and an ID document before clearing."
    return {"recommendation": "escalate" if serious else "clear", "memo": " ".join(lines) + " " + ask}


def live(app, d: Decision) -> dict:
    body = json.dumps({"model": MODEL, "max_tokens": 600, "system": PROMPT,
                       "messages": [{"role": "user", "content": json.dumps(_facts(app, d))}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, headers={
        "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        text = json.loads(resp.read())["content"][0]["text"]
    start, end = text.find("{"), text.rfind("}")
    out = json.loads(text[start:end + 1])
    if out.get("recommendation") not in ("clear", "escalate"):
        out["recommendation"] = "escalate"
    return out


def memo(app, d: Decision) -> tuple[dict, str]:
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return live(app, d), MODEL
        except Exception as e:  # never let the model's failure hide a review
            out = scripted(app, d); out["memo"] += f" (model call failed: {e})"
            return out, "template"
    return scripted(app, d), "template"
