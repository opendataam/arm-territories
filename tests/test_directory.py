from collections import Counter

import pytest

from arm_territories import load
from arm_territories.check import run


@pytest.fixture(scope="module")
def d():
    return load()


def test_checks_pass(d):
    errors, _ = run(d)
    assert errors == []


def test_sizes(d):
    active = Counter(t["type"] for t in d.territories if t["status"] == "active")
    assert active["yerevan_district"] == 12
    assert active["city"] == 48
    assert active["community"] == 69  # Khoy joined Vagharshapat in 2025
    assert active["marz"] == 10


def test_cities_of_communities(d):
    cities = {}
    for t in d.of_type("city"):
        cities.setdefault(t["community"], []).append(t["slug"])
    assert sorted(cities["AM-LO.community.alaverdi"]) == ["akhtala", "alaverdi", "shamlugh"]
    assert cities["AM-KT.community.nairi"] == ["yeghvard"]
    assert cities["AM-SH.community.ani"] == ["maralik"]
    assert len(cities) == 43  # 27 of the 70 communities have no city


def test_khoy(d):
    k = d.by_code["AM-AV.community.khoy"]
    assert (k["status"], k["valid_to"], k["successor"]) == ("abolished", "2025-11-16", "AM-AV.community.vagharshapat")


def test_cba_strata_cover_districts_once(d):
    strata = Counter(r["geography_code"] for r in d.links["arm-cba-stats"] if r["code"].startswith("AM-ER.district."))
    assert strata == {"YER_CENTER": 1, "YER_NORTH": 3, "YER_EAST": 3, "YER_SOUTH": 3, "YER_WEST": 2}


def test_source_spellings_are_alt_names(d):
    assert "Kanaker-Zeitun" in d.names("AM-ER.district.kanaker-zeytun")
    assert "Егегнадзор" in d.names("AM-VD.city.yeghegnadzor")
    assert "Եղվարդ" in d.names("AM-KT.community.nairi")


def test_statbank_and_yerevan_budget_links(d):
    sb = {r["label_hy"]: r["code"] for r in d.links["arm-statbank-db"]}
    assert sb["Նոր - Նորք"] == "AM-ER.district.nor-nork"
    assert sb["Նոր-Հաճն"] == "AM-KT.city.nor-hachn"
    assert len(sb) == 61  # 12 districts, 48 cities and Yerevan
    yb = {r["district_code"]: r["code"] for r in d.links["arm-yerevan-budget"]}
    assert yb["kanaker_zeytun"] == "AM-ER.district.kanaker-zeytun"
    assert yb["municipality"] == "AM-ER"


def test_region_budget_links(d):
    rb = {r["community_id"]: r["code"] for r in d.links["arm-reg-budgets"]}
    assert len(rb) == 72 and len(set(rb.values())) == 70  # every community, Ani and Nairi under two names
    assert rb["AM-SH.maralik"] == rb["AM-SH.ani"] == "AM-SH.community.ani"
    assert rb["AM-KT.yeghvard"] == rb["AM-KT.nairi"] == "AM-KT.community.nairi"
