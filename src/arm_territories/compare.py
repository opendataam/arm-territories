"""Compare the directory with the source repositories checked out next to it: `python -m arm_territories.compare`.

Reports what a source has and the directory lacks (or the other way round). It changes nothing; a difference
is either an update to make here or a defect of the source. Sources that are not checked out are skipped.
"""
from __future__ import annotations

import csv
import sys
import tomllib
from pathlib import Path

from .load import DATA, load

ROOT = DATA.parents[1]


def armstat(d, out):
    path = ROOT / "arm-statistics" / "series" / "territories.toml"
    if not path.exists():
        return out.append("arm-statistics: not checked out, skipped")
    src = {t["code"]: t for t in tomllib.loads(path.read_text(encoding="utf-8"))["territories"]}
    mine = d.by_code
    for c in sorted(set(src) - set(mine)):
        out.append(f"arm-statistics: {c} is not in the directory")
    for c in sorted(set(mine) - set(src)):
        out.append(f"arm-statistics: {c} of the directory is not in territories.toml")
    for c in sorted(set(src) & set(mine)):
        s, t = src[c], mine[c]
        for lang in ("hy", "ru", "en"):
            if s[lang] != t["name_" + lang]:
                out.append(f"arm-statistics: {c} name_{lang} {s[lang]!r} there, {t['name_' + lang]!r} here")
        for f in ("community", "region"):
            if s.get(f, "") != t[f]:
                out.append(f"arm-statistics: {c} {f} {s.get(f, '')!r} there, {t[f]!r} here")


def cadastre(d, out):
    path = ROOT / "arm-property-reports" / "data" / "dimensions" / "geography.csv"
    if not path.exists():
        return out.append("arm-property-reports: not checked out, skipped")
    with open(path, encoding="utf-8") as f:
        src = {r["geography_code"] for r in csv.DictReader(f)}
    linked = {r["geography_code"] for r in d.links["arm-property-reports"] if r["geography_code"]}
    for g in sorted(src - linked):
        out.append(f"arm-property-reports: geography_code {g} is not linked")
    for g in sorted(linked - src):
        out.append(f"arm-property-reports: linked geography_code {g} is no longer in geography.csv")


def budget(d, out):
    path = ROOT / "arm-budget-reports" / "data" / "arm_budget_reports.duckdb"
    if not path.exists():
        return out.append("arm-budget-reports: database not restored, skipped")
    try:
        import duckdb
    except ImportError:
        return out.append("arm-budget-reports: duckdb is not installed, skipped")
    con = duckdb.connect(str(path), read_only=True)
    rows = con.execute("""SELECT c.community_id, c.name_hy, min(t.budget_year), max(t.budget_year)
                          FROM v_community_transfer_annual t JOIN dim_community c USING (community_id)
                          WHERE t.budget_year >= 2023 GROUP BY ALL""").fetchall()
    linked = {r["community_id"]: r for r in d.links["arm-budget-reports"]}
    for cid, hy, y0, y1 in sorted(rows, key=lambda r: r[1]):
        r = linked.get(cid)
        if r is None:
            out.append(f"arm-budget-reports: {hy} ({cid}, {y0}-{y1}) is not linked")
        elif (int(r["first_year"]), int(r["last_year"])) != (y0, y1):
            out.append(f"arm-budget-reports: {hy} has budget years {y0}-{y1} there, {r['first_year']}-{r['last_year']} here")


def main() -> int:
    d, out = load(), []
    for f in (armstat, cadastre, budget):
        f(d, out)
    print("\n".join(out) if out else "no differences")
    return 0


if __name__ == "__main__":
    sys.exit(main())
