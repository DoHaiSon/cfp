"""Tests for choosing an edition's place from all its records (places.py)."""

from pipeline.adapters.openreview import is_course, skip_reason
from pipeline.normalize import date_noise, places
from pipeline.tests.conftest import candidate


def choose(records, cities, country_index, homepage=None):
    return places.choose(records, homepage, cities, country_index)


def test_country_in_text_wins_over_series_country_field(cities, country_index):
    # KSE 2026: the page says Kanazawa, the record's country is the series' usual one.
    record = candidate("official", True, acronym="KSE", year=2026, location="Kanazawa, Japan", country="Vietnam")
    result = choose([record], cities, country_index)
    assert (result["value"], result["status"], result["city"]) == ("JP", "resolved", "Kanazawa")


def test_person_name_read_as_place_loses_to_other_sources(cities, country_index):
    # ICDAR 2027: a chair's name and country next to the title, three listings agree.
    official = candidate("official", True, acronym="ICDAR", year=2027, location="Shivakumara Palaiahnakote, UK")
    listings = [candidate(source, False, acronym="ICDAR", year=2027, location="Kuala Lumpur, Malaysia")
                for source in ("aideadlines", "ccfddl", "conferencepartner")]
    result = choose([official] + listings, cities, country_index)
    assert (result["value"], result["city"], result["location"]) == ("MY", "Kuala Lumpur", "Kuala Lumpur, Malaysia")


def test_first_record_with_a_real_place_stands(cities, country_index):
    official = candidate("official", True, acronym="WISTP", year=2027, location="Paris, France")
    listings = [candidate(source, False, acronym="WISTP", year=2027, location="Djerba, Tunisia")
                for source in ("wikicfp", "edas")]
    assert choose([official] + listings, cities, country_index)["value"] == "FR"


def test_placeholders_are_no_location(cities, country_index):
    for text in ("TBD", "To be updated", "N/A", "TBA", "distributed", "to be announced"):
        assert places.is_placeholder(text), text
    assert not places.is_placeholder("Paris")
    record = candidate("conferencepartner", False, acronym="ADMA", year=2027, location="to be updated")
    result = choose([record], cities, country_index)
    assert (result["status"], result["reason"], result["location"]) == ("unknown", "no location given", None)


def test_placeholder_gives_way_to_another_record(cities, country_index):
    first = candidate("ccfddl", False, acronym="X", year=2027, location="TBD")
    second = candidate("wikicfp", False, acronym="X", year=2027, location="Lisbon, Portugal")
    assert choose([first, second], cities, country_index)["value"] == "PT"


def test_title_echo_is_no_location(cities, country_index):
    record = candidate("wikicfp", False, acronym="SSS", year=2026,
                       title="SSS 2026 : The 28th International Symposium on Stabilization, Safety, and Security",
                       name="The 28th International Symposium on Stabilization, Safety, and Security",
                       location="The 28th International Symposium on Stab")
    assert choose([record], cities, country_index)["location"] is None
    real = candidate("wikicfp", False, acronym="W", year=2024, name="Workshop held in Cape Town, South Africa",
                     location="Cape Town, South Africa")
    assert choose([real], cities, country_index)["value"] == "ZA"


def test_city_inside_a_venue_name(cities, country_index):
    cases = {
        "Mercure Amsterdam City Hotel": ("NL", "Amsterdam"),
        "Université Paris-Saclay": ("FR", "Paris"),
        "Hong Kong Disneyland": ("HK", "Hong Kong"),
        "Melbourne-Australia Online Conference": ("AU", "Melbourne"),
        "Arizona State University": ("US", None),
    }
    for text, (code, city) in cases.items():
        result = choose([candidate("wikicfp", False, acronym="X", year=2027, location=text)], cities, country_index)
        assert result["value"] == code, text
        if city:
            assert result["city"] == city, text


def test_domain_with_unknown_place(cities, country_index):
    record = candidate("wikicfp", False, acronym="R", year=2026, location="Hradec nad Moravicí")
    assert choose([record], cities, country_index, "https://www.radioelektronika.cz/")["value"] == "CZ"
    # Domains chosen for their look never decide, nor does a domain without a place.
    assert choose([record], cities, country_index, "https://example.io/")["status"] == "unknown"
    empty = candidate("official", True, acronym="R", year=2026)
    assert choose([empty], cities, country_index, "https://www.example.cz/")["status"] == "unknown"


def test_region_settles_an_ambiguous_city(cities, country_index):
    result = places.settle({"value": None, "status": "ambiguous", "method": "city_table", "city": "Salvador",
                            "reason": "", "candidates": ["BR", "SV"], "corrected_city": None},
                           "Salvador, Bahia", None, cities, country_index)
    assert (result["value"], result["method"]) == ("BR", "city+region")


def test_first_city_settles_cities_of_two_countries(cities, country_index):
    result = places.settle({"value": None, "status": "ambiguous", "method": "city_table", "city": "Sydney",
                            "reason": "", "candidates": ["AU", "FR", "US"], "corrected_city": None},
                           "Sydney, Paris, Atlanta", None, cities, country_index)
    assert (result["value"], result["city"]) == ("AU", "Sydney")


def test_ambiguous_city_takes_country_of_another_record(cities, country_index):
    first = candidate("official", True, acronym="V", year=2027, location="Vienna")
    second = candidate("wikicfp", False, acronym="V", year=2027, location="Austria")
    result = choose([first, second], cities, country_index)
    assert (result["value"], result["city"]) == ("AT", "Vienna")


def test_city_is_the_place_not_the_venue(cities, country_index):
    record = candidate("official", True, acronym="T", year=2027, location="Christian Schilling (Aalborg University, Denmark")
    assert choose([record], cities, country_index)["city"] == "Aalborg"
    record = candidate("official", True, acronym="M", year=2027, location="Albany, New York, USA")
    assert choose([record], cities, country_index)["city"] == "Albany"


def edition(edition_id, kind="workshop", parent_id=None, country=None, status="unknown", location=None,
            candidates=(), city=None):
    return {"id": edition_id, "parent_id": parent_id, "kind": {"value": kind}, "fix": {}, "location": location,
            "country": {"value": country, "status": status}, "city": city, "country_reason": "x",
            "country_candidates": list(candidates)}


def test_workshop_takes_its_parent_place():
    parent = edition("neurips-2026", "conference", country="AU", status="resolved", location="Sydney, Australia",
                     city="Sydney")
    silent = edition("wiml-2026", parent_id="neurips-2026")
    athens = edition("oracle-2027", parent_id="neurips-2026", status="ambiguous", location="Sydney, Paris",
                     candidates=("AU", "FR"), city="Sydney")
    other = edition("x-2026", parent_id="neurips-2026", status="ambiguous", location="Athens",
                    candidates=("GR", "US"), city="Athens")
    changed = places.inherit_from_parent([parent, silent, athens, other])
    assert changed == ["wiml-2026", "oracle-2027"]
    assert (silent["country"]["value"], silent["city"], silent["location"]) == ("AU", "Sydney", "Sydney, Australia")
    assert athens["country"] == {"value": "AU", "status": "resolved", "method": "parent"}
    assert other["country"]["status"] == "ambiguous"


def test_conference_without_place_keeps_none():
    parent = edition("a-2026", "conference", country="AU", status="resolved", location="Sydney", city="Sydney")
    child = edition("b-2026", "conference", parent_id="a-2026")
    assert places.inherit_from_parent([parent, child]) == []


def test_dropped_dates_noise():
    window = {"reason": "too_long", "lone": False}
    site_open = {"reason": "wrong_year", "lone": True}
    last_year = {"reason": "wrong_year", "lone": False}
    assert date_noise.only_noise([window, site_open])
    assert not date_noise.only_noise([window, last_year])
    assert not date_noise.only_noise([{"reason": "end_before_start", "lone": False}])
    assert not date_noise.only_noise([])


def test_course_ids_are_skipped():
    assert is_course("SFU.ca/Spring_2027/CMPT105W")
    assert skip_reason("SFU.ca/Spring_2027/CMPT105W", 2026) == "course"
    assert is_course("hanyang.ac.kr/HYU/2026/CSE4057")
    for venue in ("NeurIPS.cc/2026/Workshop/WiML", "thecvf.com/WACV/2027/Workshop/CALIPOSE",
                  "HiPEAC.net/2027/Workshop/APEX-AI", "IEEE.org/ICICIP/2027/Conference"):
        assert not is_course(venue), venue
