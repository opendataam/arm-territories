"""Build dist/: a DuckDB database, Parquet files and one JSON file from the CSV directory.

`python -m arm_territories.build` (needs duckdb). The checks run first; nothing is written if they fail.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from .check import run
from .load import DATA, load

DIST = DATA.parent / "dist"

VIEWS = """
CREATE VIEW v_territory AS
SELECT t.*, p.name_en AS marz_name_en, c.name_en AS community_name_en
FROM territories t LEFT JOIN territories p ON p.code = t.marz LEFT JOIN territories c ON c.code = t.community;

CREATE VIEW v_name AS
SELECT code, 'hy' AS lang, name_hy AS name, 'official' AS kind FROM territories
UNION ALL SELECT code, 'ru', name_ru, 'official' FROM territories
UNION ALL SELECT code, 'en', name_en, 'official' FROM territories
UNION ALL SELECT code, lang, name, 'alt:' || source FROM alt_names;

-- territories in force on a date: SELECT * FROM v_validity WHERE DATE '2026-01-01' >= coalesce(valid_from, DATE '1991-01-01') AND DATE '2026-01-01' < coalesce(valid_to, DATE '9999-12-31')
CREATE VIEW v_validity AS
SELECT code, type, marz, status, TRY_CAST(nullif(valid_from, '') AS DATE) AS valid_from,
       TRY_CAST(nullif(valid_to, '') AS DATE) AS valid_to, nullif(successor, '') AS successor
FROM territories;
"""


def main() -> int:
    d = load()
    errors, _ = run(d)
    if errors:
        print("\n".join("ERROR: " + e for e in errors))
        return 1
    import duckdb

    tmp = DIST.with_name("dist.building")
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir()
    con = duckdb.connect(str(tmp / "territories.duckdb"))
    tables = {"territories": DATA / "territories.csv", "alt_names": DATA / "alt_names.csv",
              "events": DATA / "events.csv", "sources": DATA / "sources.csv"}
    tables |= {"link_" + p.stem.replace("-", "_"): p for p in sorted((DATA / "links").glob("*.csv"))}
    for name, path in tables.items():
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_csv(?, header = true, all_varchar = true)", [str(path)])
        con.execute(f"COPY {name} TO '{(tmp / (name + '.parquet')).as_posix()}' (FORMAT parquet)")
    con.execute(VIEWS)
    con.close()

    doc = {"territories": d.territories, "alt_names": d.alt_names, "events": d.events, "links": d.links, "sources": d.sources}
    (tmp / "territories.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.rmtree(DIST, ignore_errors=True)
    tmp.rename(DIST)
    print(f"dist/: territories.duckdb, territories.json and {len(tables)} Parquet files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
