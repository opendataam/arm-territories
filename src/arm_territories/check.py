"""Checks of the directory: `python -m arm_territories.check`. Exits with 1 if any check fails."""
from __future__ import annotations

import re
import sys
from collections import Counter

from .load import Directory, load

TYPES = {"country", "capital", "marz", "yerevan_district", "city", "community", "region"}
STATUSES = {"active", "abolished", "historical"}
EVENT_STATUSES = {"in_force", "adopted", "proposed"}
CODE = re.compile(r"^AM(-[A-Z]{2}(\.(district|city|community|region)\.[a-z0-9-]+)?)?$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SCRIPT = {"hy": re.compile(r"[\u0531-\u058F]"), "ru": re.compile(r"[\u0400-\u04FF]"), "en": re.compile(r"^[A-Za-z][A-Za-z .'-]*$")}
TYPE_IN_CODE = {"yerevan_district": "district", "city": "city", "community": "community", "region": "region"}
# expected sizes; a change of the administrative division changes them on purpose
EXPECTED = {"marz": 10, "capital": 1, "yerevan_district": 12, "city": 48, "region": 37, "community": 70}


def run(d: Directory) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    notes: list[str] = []
    err = errors.append
    by = d.by_code

    # ---- territories
    dup = [c for c, n in Counter(t["code"] for t in d.territories).items() if n > 1]
    if dup:
        err(f"duplicate codes: {dup}")
    for t in d.territories:
        c, typ = t["code"], t["type"]
        if not CODE.match(c):
            err(f"{c}: malformed code")
        if typ not in TYPES:
            err(f"{c}: unknown type {typ}")
        if t["status"] not in STATUSES:
            err(f"{c}: unknown status {t['status']}")
        if typ in TYPE_IN_CODE and f".{TYPE_IN_CODE[typ]}." not in c:
            err(f"{c}: type {typ} does not match the code")
        if typ != "country":
            if t["marz"] != c[:5]:
                err(f"{c}: marz {t['marz']} does not match the code")
            if t["parent"] not in by:
                err(f"{c}: unknown parent {t['parent']}")
        if typ == "yerevan_district" and t["parent"] != "AM-ER":
            err(f"{c}: a district must have the parent AM-ER")
        if typ in ("city", "community", "region") and t["parent"] != t["marz"]:
            err(f"{c}: parent must be the marz")
        if t["slug"] != (c.split(".")[-1] if "." in c else ("am" if c == "AM" else c[3:].lower())):
            err(f"{c}: slug {t['slug']} is not the last part of the code")
        for lang in ("hy", "ru", "en"):
            v = t["name_" + lang]
            if not v or not SCRIPT[lang].search(v):
                err(f"{c}: name_{lang} {v!r} is empty or not in its script")
        if t["community"]:
            k = by.get(t["community"])
            if typ != "city":
                err(f"{c}: only a city has a community")
            elif not k or k["type"] != "community" or k["marz"] != t["marz"]:
                err(f"{c}: community {t['community']} is not a community of the same marz")
        if t["region"]:
            k = by.get(t["region"])
            if not k or k["type"] != "region" or k["marz"] != t["marz"]:
                err(f"{c}: region {t['region']} is not a region of the same marz")
        if typ == "city" and not t["community"]:
            err(f"{c}: a city must belong to a community")
        for f in ("valid_from", "valid_to"):
            if t[f] and not DATE.match(t[f]):
                err(f"{c}: {f} {t[f]!r} is not a date")
        if t["status"] == "abolished" and not (t["valid_to"] and t["successor"]):
            err(f"{c}: an abolished territory needs valid_to and successor")
        if t["successor"]:
            s = by.get(t["successor"])
            if not s or s["type"] != typ or s["status"] != "active":
                err(f"{c}: successor {t['successor']} is not an active territory of the same type")
        if t["status"] == "historical" and typ != "region":
            err(f"{c}: only pre-reform regions are historical")
    counts = Counter(t["type"] for t in d.territories)
    for typ, n in EXPECTED.items():
        if counts[typ] != n:
            err(f"{counts[typ]} territories of type {typ}, expected {n}")
    centres = Counter(t["marz"] for t in d.territories if t["is_marz_center"] == "true")
    for m in d.of_type("marz"):
        if centres[m["code"]] != 1:
            err(f"{m['code']}: {centres[m['code']]} marz centres, expected 1")
    slugs = Counter((t["marz"], t["type"], t["slug"]) for t in d.territories)
    for k, n in slugs.items():
        if n > 1:
            err(f"slug {k} is not unique")

    # ---- alternative names
    for a in d.alt_names:
        if a["code"] not in by:
            err(f"alt name {a['name']!r}: unknown code {a['code']}")
        if a["lang"] not in SCRIPT:
            err(f"alt name {a['name']!r}: unknown language {a['lang']}")
    # the same name for several territories of one type and marz is ambiguous
    owners: dict[tuple[str, str, str], set[str]] = {}
    for t in d.territories:
        for v in d.names(t["code"]):
            owners.setdefault((t["marz"], t["type"], v.casefold()), set()).add(t["code"])
    for (m, typ, v), codes in owners.items():
        if len(codes) > 1:
            err(f"name {v!r} is shared by {sorted(codes)}")

    # ---- events
    applied = {}
    for e in d.events:
        eid = e["event_id"]
        if e["status"] not in EVENT_STATUSES:
            err(f"event {eid}: unknown status {e['status']}")
        for f in ("decided", "effective"):
            if e[f] and not DATE.match(e[f]):
                err(f"event {eid}: {f} is not a date")
        codes = e["from_codes"].split()
        for c in codes + [e["to_code"]]:
            if c not in by:
                err(f"event {eid}: unknown code {c}")
        if not e["sources"]:
            err(f"event {eid}: no source")
        if e["status"] == "in_force":
            if not e["effective"]:
                err(f"event {eid}: an event in force needs an effective date")
            for c in codes:
                applied[c] = (e["effective"], e["to_code"])
    for t in d.territories:
        if t["status"] == "abolished":
            if applied.get(t["code"]) != (t["valid_to"], t["successor"]):
                err(f"{t['code']}: abolished, but no event in force gives valid_to {t['valid_to']} and successor {t['successor']}")
        elif t["code"] in applied:
            err(f"{t['code']}: an event in force abolishes it, but its status is {t['status']}")

    # ---- links
    for name, rows in d.links.items():
        for r in rows:
            if r["code"] and r["code"] not in by:
                err(f"links/{name}: unknown code {r['code']}")
    cad = d.links.get("arm-property-reports", [])
    cad_codes = Counter(r["code"] for r in cad)
    for t in d.of_type("yerevan_district", "city"):
        if cad_codes[t["code"]] != 1:
            err(f"links/arm-property-reports: {t['code']} linked {cad_codes[t['code']]} times, expected once")
    absent = [r["code"] for r in cad if r["status"] == "absent_in_dimension"]
    if absent:
        notes.append(f"arm-property-reports: {len(absent)} towns are not in the source's geography dimension: {', '.join(absent)}")
    cba = d.links.get("arm-cba-stats", [])
    cba_codes = Counter(r["code"] for r in cba)
    for t in d.of_type("yerevan_district"):
        if cba_codes[t["code"]] != 1:
            err(f"links/arm-cba-stats: {t['code']} must be in exactly one stratum")
    mf = d.links.get("arm-budget-reports", [])
    years = range(2023, 2027)
    for t in d.of_type("community"):
        ys = Counter(y for r in mf if r["code"] == t["code"] for y in range(int(r["first_year"]), int(r["last_year"]) + 1))
        end = int(t["valid_to"][:4]) if t["valid_to"] else 9999
        for y in years:
            if y == end:
                continue  # the budget of the year of a change may or may not carry the old community
            want = 1 if y < end else 0
            if ys[y] != want:
                err(f"links/arm-budget-reports: {t['code']} has {ys[y]} budget rows for {y}, expected {want}")
    if Counter(r["community_id"] for r in mf).most_common(1)[0][1] > 1:
        err("links/arm-budget-reports: a community_id is linked twice")
    # Statbank names every district and city once; the Yerevan budget every district once
    for name, types in (("arm-statbank-db", ("yerevan_district", "city")), ("arm-yerevan-budget", ("yerevan_district",))):
        linked = Counter(r["code"] for r in d.links.get(name, []))
        for t in d.of_type(*types):
            if linked[t["code"]] != 1:
                err(f"links/{name}: {t['code']} linked {linked[t['code']]} times, expected once")
    # the reports of the marzes name every community; some stand under two ids, no id stands for two communities
    rb = d.links.get("arm-reg-budgets", [])
    if rb:
        linked = {r["code"] for r in rb}
        for t in d.of_type("community"):
            if t["code"] not in linked:
                err(f"links/arm-reg-budgets: {t['code']} is not linked")
        if Counter(r["community_id"] for r in rb).most_common(1)[0][1] > 1:
            err("links/arm-reg-budgets: a community_id is linked twice")
    tm = d.links.get("arm-tax-major", [])
    unmapped = [r["label_hy"] for r in tm if not r["code"]]
    if unmapped:
        notes.append(f"arm-tax-major: {len(unmapped)} of {len(tm)} locations are villages without a community: {', '.join(unmapped)}")

    # ---- summary
    active = Counter(t["type"] for t in d.territories if t["status"] == "active")
    notes.insert(0, "active: " + ", ".join(f"{k} {v}" for k, v in sorted(active.items())) +
                 f"; abolished {sum(t['status'] == 'abolished' for t in d.territories)}; "
                 f"events {len(d.events)} ({sum(e['status'] == 'in_force' for e in d.events)} in force)")
    return errors, notes


def main() -> int:
    errors, notes = run(load())
    for n in notes:
        print("note:", n)
    for e in errors:
        print("ERROR:", e)
    print("OK" if not errors else f"{len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
