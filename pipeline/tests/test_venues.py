"""Tests for editions held in more than one place."""

from pipeline.adapters import official_pages as official
from pipeline.normalize import venues
from pipeline.tests.conftest import candidate

NEURIPS_PAGE = """
<html><head><title>NeurIPS 2026</title></head><body>
<h1>The Fortieth Annual Conference on Neural Information Processing Systems</h1>
<p>This year NeurIPS will be held in Sydney, Atlanta, and Paris.</p>
<div>Sydney</div><div>(Main)</div><div>Dec 6 - 12</div>
<div>Atlanta</div><div>(Satellite)</div><div>Dec 9 - 13</div>
<div>Paris</div><div>(Satellite)</div><div>Dec 9 - 13</div>
</body></html>
"""


def record(source, official_source=False, **fields):
    fields.setdefault("source_id", f"{source}-neurips26")
    fields.setdefault("acronym", "NeurIPS")
    fields.setdefault("year", 2026)
    fields.setdefault("name", "Conference on Neural Information Processing Systems")
    return candidate(source=source, official=official_source, **fields)


def resolve(cluster, cities, country_index, year=2026):
    return venues.resolve(cluster, year, None, cities, country_index)


def test_semicolon_list_with_dates_by_place(cities, country_index):
    item = record("ccfddl", location="Sydney, Australia; Atlanta, USA; Paris, France",
                  when="December 8-10 (Sydney), December 9-11 (Atlanta and Paris), 2026")
    found = resolve([item], cities, country_index)
    assert [(venue["city"], venue["country"]) for venue in found] == [("Sydney", "AU"), ("Atlanta", "US"),
                                                                      ("Paris", "FR")]
    assert (found[0]["start"], found[0]["end"]) == ("2026-12-08", "2026-12-10")
    assert (found[1]["start"], found[1]["end"]) == ("2026-12-09", "2026-12-11")


def test_main_venue_and_satellites_from_text(cities, country_index):
    item = record("aideadlines", location="Sydney, Australia",
                  extra={"venue": "International Convention Centre, Sydney, Australia (Main venue, Dec 6-12). "
                                  "Satellite events at Georgia World Congress Center, Atlanta, USA (Dec 9-13) "
                                  "and Paris, France (Dec 9-13)."})
    found = resolve([item], cities, country_index)
    assert [venue["city"] for venue in found] == ["Sydney", "Atlanta", "Paris"]
    assert [venue.get("role") for venue in found] == ["main", "satellite", "satellite"]
    assert found[0]["start"] == "2026-12-06"


def test_one_place_gives_no_list(cities, country_index):
    item = record("ccfddl", location="Seoul, South Korea", when="July 12-18, 2026")
    assert resolve([item], cities, country_index) == []


def test_hybrid_and_country_names_with_and_are_one_place(cities, country_index):
    for text in ("Paris, France and Online", "Port of Spain, Trinidad and Tobago", "Sarajevo, Bosnia and Herzegovina",
                 "Hong Kong, China (Hybrid)"):
        assert resolve([record("ccfddl", location=text)], cities, country_index) == [], text


def test_hotel_list_falls_back_to_next_record(cities, country_index):
    hotel = record("aideadlines", location="San Diego, USA",
                   extra={"venue": "San Diego Convention Center, USA & Hilton Mexico City Reforma, Mexico"})
    listed = record("ccfddl", location="San Diego Convention Center, USA; Mexico City, Mexico",
                    when="December 3-5 (San Diego and Mexico City), 2025")
    found = resolve([hotel, listed], cities, country_index, year=2025)
    assert [(venue["city"], venue["country"]) for venue in found] == [("San Diego", "US"), ("Mexico City", "MX")]
    assert found[1]["start"] == "2025-12-03"


def test_address_is_not_a_list(cities, country_index):
    item = record("wikicfp", location="Na Pankraci 1683/127, Prague 130 67; Czech Republic")
    assert resolve([item], cities, country_index) == []


def test_official_page_list_comes_first(cities, country_index):
    page = official.extract_page(NEURIPS_PAGE, "NeurIPS", 2026, None, official.country_names())
    assert [site["location"] for site in page["venues"]] == ["Sydney", "Atlanta", "Paris"]
    site = record("official", official_source=True, venues=page["venues"], location="Sydney")
    other = record("ccfddl", location="Sydney, Australia; Atlanta, USA; Paris, France")
    found = resolve([other, site], cities, country_index)
    assert [(venue["city"], venue["country"], venue.get("role")) for venue in found] == [
        ("Sydney", "AU", "main"), ("Atlanta", "US", "satellite"), ("Paris", "FR", "satellite")]
    assert (found[1]["start"], found[1]["end"]) == ("2026-12-09", "2026-12-13")


def test_single_place_page_has_no_sites():
    text = "<html><body><p>ICML 2026 will be held in Seoul, South Korea.</p></body></html>"
    page = official.extract_page(text, "ICML", 2026, None, official.country_names())
    assert not page.get("venues")


def test_settle_place_sets_unresolved_country_from_main_venue():
    edition = {"city": None, "country": {"value": None, "status": "unknown", "method": None},
               "venues": [{"city": "Bogota", "country": "CO"}, {"city": "Tianjin", "country": "CN"}]}
    venues.settle_place(edition)
    assert edition["city"] == "Bogota"
    assert edition["country"]["value"] == "CO" and edition["country"]["method"] == "venues"


def test_settle_place_puts_edition_city_first():
    edition = {"city": "Paris", "country": {"value": "FR", "status": "resolved", "method": "text_country"},
               "venues": [{"city": "Sydney", "country": "AU"}, {"city": "Paris", "country": "FR"}]}
    venues.settle_place(edition)
    assert [venue["city"] for venue in edition["venues"]] == ["Paris", "Sydney"]


def test_one_address_on_a_page_is_not_a_site_list():
    countries = official.country_names()
    for sentence in ("APS 2027 will be held in Seattle, Washington.",
                     "The conference will be held in Salt Lake City, Utah, USA.",
                     "AIRC 2027 will take place at Arizona State University, Tempe, AZ, USA.",
                     "The conference will be held in Lianyungang, Jiangsu, China.",
                     "USENIX Security 2027 will take place in Denver, CO, USA."):
        page = official.extract_page(f"<html><body><p>{sentence}</p></body></html>", "APS", 2027, None, countries)
        assert not page.get("venues"), sentence


def test_list_with_and_keeps_state_codes_with_their_city():
    countries = official.country_names()
    assert official.site_list("Seattle, WA and Paris, France", countries) == ["Seattle, WA", "Paris, France"]


def test_old_site_list_without_roles_is_not_used(cities, country_index):
    old = record("official", official_source=True, location="Seattle",
                 venues=[{"location": "Seattle", "role": None, "when": None},
                         {"location": "Washington, USA", "role": None, "when": None}])
    assert resolve([old], cities, country_index) == []
    new = record("official", official_source=True, location="Seattle",
                 venues=[{"location": "Seattle, USA", "role": None, "when": None},
                         {"location": "Paris, France", "role": None, "when": None}],
                 extra={"sites_rule": official.SITES_RULE})
    assert [venue["city"] for venue in resolve([new], cities, country_index)] == ["Seattle", "Paris"]


def test_state_code_is_not_a_city(cities, country_index):
    item = record("ccfddl", location="Denver; CO, USA")
    assert resolve([item], cities, country_index) == []
