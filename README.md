# Territorial directory of Armenia

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

One code for every administrative district of Yerevan, community, city and marz of Armenia, with names in Armenian,
Russian and English, other spellings, changes of the community composition, and links to the identifiers each
[Open Data Armenia](https://github.com/opendataam) data repository uses for the same territory. Statistical
sources name places in their own way (`ք. Աշտարակ`, `Աշտարակի համայնք`, `Ashtarak town`, `ashtarak`,
`Kanaker-Zeitun` / `Kanaker-Zeytun`, a budget line for "Yeghvard" that is the Nairi community); the directory joins
them.

| Type | Active | Example code |
|---|---|---|
| `country` | 1 | `AM` |
| `capital` (Yerevan: a marz, a community and a city) | 1 | `AM-ER` |
| `marz` | 10 | `AM-LO` |
| `yerevan_district` | 12 | `AM-ER.district.kentron` |
| `community` (enlarged, after the 2016–2022 reform) | 69, plus 1 abolished (Khoy) | `AM-LO.community.alaverdi` |
| `city` | 48 (in 43 communities) | `AM-LO.city.akhtala` |
| `region` (pre-reform տարածաշրջան, historical) | 37 | `AM-LO.region.tumanyan` |

## Files

| File | Contents |
|---|---|
| `data/territories.csv` | One row per territory (fields below) |
| `data/alt_names.csv` | Other spellings: `code, lang, name, source` (the repository where the spelling occurs) |
| `data/events.csv` | Changes of the composition: mergers in force, adopted and proposed, with sources |
| `data/sources.csv` | The source repositories and the snapshots the directory was built from |
| `data/links/<repository>.csv` | How each repository names the territory (table below) |

Fields of `territories.csv`:

| Field | Meaning |
|---|---|
| `code` | `AM`, `AM-<marz>` ([ISO 3166-2:AM](https://en.wikipedia.org/wiki/ISO_3166-2:AM)), `<marz>.<type>.<slug>` |
| `type` | One of the types above |
| `marz`, `parent` | The marz (ISO code) and the parent: the marz for cities, communities and regions, `AM-ER` for districts |
| `community`, `region` | For a city: its enlarged community (2022 census) and its pre-reform region |
| `slug` | The last part of the code, unique within a marz and type; usable in addresses |
| `name_hy`, `name_ru`, `name_en` | Names in the nominative without `ք.`, `համայնք`, `մարզ`; Russian and English as Armstat writes them |
| `iso_code`, `is_marz_center` | ISO code of a marz; `true` for the centre of a marz |
| `status` | `active`, `abolished` (merged into `successor`), `historical` (pre-reform regions) |
| `valid_from`, `valid_to`, `successor` | Dates of validity, `valid_to` exclusive; the territory that took over |
| `note` | Remarks in English |

Links:

| File | Key in the source | Relation |
|---|---|---|
| `links/arm-property-reports.csv` | `geography_code` of the Cadastre reports | 1:1 for 12 districts and 45 towns; Dastakert, Agarak and Shamlugh occur in the price tables but are missing from the source's dimension (`absent_in_dimension`) |
| `links/arm-cba-stats.csv` | `geography_code` of the residential property price index | Districts → 5 price strata of Yerevan (Centre: Kentron; North: Arabkir, Davtashen, Kanaker-Zeytun; East: Avan, Nor Nork, Nork-Marash; South: Erebuni, Nubarashen, Shengavit; West: Ajapnyak, Malatia-Sebastia); marzes → one stratum "outside Yerevan" |
| `links/arm-budget-reports.csv` | `community_id` of the state-budget transfers, budget years 2023–2027 | 1:1 per year; Nairi appears as "Yeghvard" in 2023–2025 |
| `links/arm-tax-major.csv` | Location of large taxpayers as published by the State Revenue Committee | Districts, cities, and villages that give their name to a community; other villages stay unlinked |
| `links/arm-meteomonitoring-reports.csv` | City aggregates of the air-monitoring report | 1:1 |
| `links/arm-statbank-db.csv` | Armenian labels of the dimensions "administrative regions" (Yerevan) and "urban areas" of Armstat's Statbank tables | 1:1 for the 12 districts, 48 cities and Yerevan; Statbank writes "Նոր - Նորք", "Նոր-Հաճն" |
| `links/arm-yerevan-budget.csv` | `district_code` of the Yerevan city budget | 1:1 for the 12 districts; `municipality` is the city hall without the districts |
| `links/arm-reg-budgets.csv` | `community_id` of the reports on community budgets published by the marz administrations | Every community at least once; Ani also stands under "Maralik" and Nairi under "Yeghvard" (one side of the budget each); Khoy until 2025 |

The codes are those of [`arm-statistics`](https://github.com/opendataam/arm-statistics) (`series/territories.toml`),
from which the directory was seeded: Armstat series link to it without a mapping table.

## Changes of the composition

The enlargement of communities continues after 2022. The directory keeps every territory that has data, with
dates, and applies only changes in force:

| Change | Status | Date |
|---|---|---|
| Khoy → Vagharshapat (Armavir) | in force | first council election 16.11.2025 |
| Gyulagarak, Lori Berd → Stepanavan (Lori) | adopted, second reading | 17.06.2026, effective date not known |
| Tatev, Tegh → Goris (Syunik) | adopted, second reading | 17.06.2026, effective date not known |
| Areni, Yeghegis → Yeghegnadzor (Vayots Dzor) | adopted, second reading | 17.06.2026, effective date not known |
| Pambak → Vanadzor (Lori) | bill | — |

A value belongs to the territory and the boundaries in which it was published. Values of a predecessor and its
successor are not added up or recalculated; an abolished community keeps its code and its data.

## Use

Python, standard library only:

```python
import csv
rows = list(csv.DictReader(open("data/territories.csv", encoding="utf-8")))
districts = [r["name_en"] for r in rows if r["type"] == "yerevan_district"]
```

DuckDB, straight from the CSV files (or from GitHub without cloning):

```sql
SELECT c.name_en AS community, string_agg(t.name_en, ', ') AS cities
FROM 'data/territories.csv' t JOIN 'data/territories.csv' c ON c.code = t.community
WHERE t.type = 'city' GROUP BY 1 HAVING count(*) > 1;

-- the Cadastre's code of every Yerevan district
SELECT t.code, t.name_en, l.geography_code
FROM 'data/territories.csv' t JOIN 'data/links/arm-property-reports.csv' l USING (code)
WHERE t.type = 'yerevan_district';
```

As a package: `from arm_territories import load; d = load(); d.names("AM-KT.community.nairi")`.

`make build` writes `dist/`: `territories.duckdb` (all tables, views `v_territory`, `v_name`, `v_validity`),
one Parquet file per table and `territories.json`.

## Checks and maintenance

```bash
make check     # the CSV files are consistent (Python 3.11+, no dependencies)
make compare   # differences with arm-statistics, arm-property-reports and arm-budget-reports checked out next to it
make test
make build     # dist/ (needs duckdb; `uv run --with duckdb` provides it)
```

`make check` fails on duplicate codes or slugs, a parent, community, region or successor that does not exist or
is of the wrong type, a name in the wrong script, a name shared by two territories of one type and marz, an
abolished territory without an event in force (or the other way round), a district outside exactly one price
stratum, a district or city without its Cadastre link, and a community without exactly one budget row per year.

To record a merger: add a row to `data/events.csv` with its sources; once it is in force, set `status =
abolished`, `valid_to` and `successor` of each absorbed community. Dates of adopted changes are added when the law
takes effect, not from a draft budget.

## Used by

[arm-statistics](https://github.com/opendataam/arm-statistics) (the same codes) ·
[arm-property-reports](https://github.com/opendataam/arm-property-reports) ·
[arm-cba-stats](https://github.com/opendataam/arm-cba-stats) ·
[arm-budget-reports](https://github.com/opendataam/arm-budget-reports) ·
[arm-tax-major](https://github.com/opendataam/arm-tax-major) ·
[arm-statbank-db](https://github.com/opendataam/arm-statbank-db) ·
[arm-yerevan-budget](https://github.com/opendataam/arm-yerevan-budget) ·
[arm-reg-budgets](https://github.com/opendataam/arm-reg-budgets) ·
[arm-meteomonitoring-reports](https://meteomonitoring.am/web/information-platform/publications) ·
[Data Armenia](https://github.com/opendataam/arm-dataarmenia) (profiles of districts, communities and cities)

## Limitations

- Villages and the ~900 communities before the enlargement are not included; there is no table "old community →
  enlarged community" or "village → community" yet.
- No boundaries, coordinates or areas yet.
- Russian and English names follow Armstat; other spellings are in `alt_names.csv`.
- The Khoy merger is confirmed by the state budget for 2026 and by the first election of the enlarged Vagharshapat
  community; the text of the decision has not been found.

Names and administrative division: official publications of the Republic of Armenia. No licence for the repository
has been chosen yet.
