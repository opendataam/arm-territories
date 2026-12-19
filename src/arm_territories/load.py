"""Reading the CSV files of the directory with the standard library only."""
from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"
LINKS = DATA / "links"


def read_csv(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@dataclass
class Directory:
    territories: list[dict[str, str]]
    alt_names: list[dict[str, str]]
    events: list[dict[str, str]]
    sources: list[dict[str, str]]
    links: dict[str, list[dict[str, str]]] = field(default_factory=dict)

    @property
    def by_code(self) -> dict[str, dict[str, str]]:
        return {t["code"]: t for t in self.territories}

    def of_type(self, *types: str, status: str | None = None) -> list[dict[str, str]]:
        return [t for t in self.territories if t["type"] in types and (status is None or t["status"] == status)]

    def names(self, code: str) -> set[str]:
        """Official names and other spellings of a territory."""
        t = self.by_code[code]
        return {t["name_hy"], t["name_ru"], t["name_en"]} | {a["name"] for a in self.alt_names if a["code"] == code}


def load(data: Path = DATA) -> Directory:
    links = {p.stem: read_csv(p) for p in sorted((data / "links").glob("*.csv"))}
    return Directory(
        territories=read_csv(data / "territories.csv"),
        alt_names=read_csv(data / "alt_names.csv"),
        events=read_csv(data / "events.csv"),
        sources=read_csv(data / "sources.csv"),
        links=links,
    )
