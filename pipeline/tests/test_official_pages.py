"""Tests of the official homepage adapter (source ``official``)."""

import json
from datetime import date
from pathlib import Path

import jsonschema
import pytest
import yaml

from pipeline.adapters import official_pages as official
from pipeline.adapters.http import Response
from pipeline.tests.conftest import candidate

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "official"
REPO = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((REPO / "schemas" / "raw_record.schema.json").read_text(encoding="utf-8"))
ATMAE_NAME = "International Conference on Advanced Technologies in Mechanical, Automotive and Energy Engineering"
ICCIES_NAME = "International Conference on Computational Intelligence in Engineering Science"
GSETS_NAME = "International Conference on Green Solutions and Emerging Technologies for Sustainability"


def page(name):
    """Text of a fixture page."""
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def countries():
    """Folded country names of the taxonomy."""
    return official.country_names()


class FakeClient:
    """Client double that answers from a dict and logs like PoliteClient."""

    def __init__(self, pages):
        self.pages = pages
        self.log = []

    def get(self, url):
        status, text = self.pages.get(url, (404, ""))
        self.log.append((url, status))
        return Response(url, status, text)

    def summary(self):
        counts = {}
        for _, status in self.log:
            counts[status] = counts.get(status, 0) + 1
        return counts


def by_type(milestones):
    """Milestones keyed by type."""
    return {item["type"]: item for item in milestones}


def test_atmae_important_dates_and_title_block(countries):
    result = official.extract_page(page("atmae-2027.html"), "ATMAE", 2027, ATMAE_NAME, countries)
    found = by_type(result["milestones"])
    assert found["submission"]["at"] == "February 15, 2027"
    assert found["submission"]["label"] == "Manuscript submission deadline"
    assert found["notification"]["at"] == "April 19, 2027"
    assert found["camera_ready"]["at"] == "April 30, 2027"
    assert found["registration"]["at"] == "May 7, 2027"
    assert result["when"] == "July 16–17, 2027"
    assert result["location"] == "Da Nang, Vietnam"
    assert "important_dates" in result["found"]


def test_iccies_home_has_no_dates_but_links_to_them(countries):
    result = official.extract_page(page("iccies-2027.html"), "ICCIES", 2027, ICCIES_NAME, countries)
    assert result["milestones"] == []
    # "2027, April 13-15" is read by the normalizer as a start only, so the
    # full range written lower on the page is preferred.
    assert result["when"] == "13 - 15 April 2027"
    assert result["location"] == "Ho Chi Minh City, Vietnam"
    links = official.date_links("https://iccies.tdtu.edu.vn/2027/", result["links"])
    assert links[0] == "https://iccies.tdtu.edu.vn/2027/dates/"
    assert len(links) <= 2


def test_gsets_struck_dates_and_labelled_lines(countries):
    result = official.extract_page(page("gsets-2027.html"), "GSETS", 2027, GSETS_NAME, countries)
    found = by_type(result["milestones"])
    # Both abstract dates are struck (closed): the extended one is the latest.
    assert found["abstract"]["at"] == "23 November, 2026"
    assert found["abstract"]["previous"] == ["7 November, 2026"]
    assert found["submission"]["at"] == "31 December, 2026"
    assert found["registration"]["at"] == "10 March, 2027"
    # "Abstract acceptance" and "Estimated review" are not main-track deadlines.
    assert "notification" not in found
    assert set(found) == {"abstract", "submission", "registration"}
    assert result["when"] == "8 - 10 April, 2027"
    assert result["location"] == "Ho Chi Minh City, Vietnam"
    assert result["venue"] == "HUTECH University (Thu Duc Campus), Ho Chi Minh City, Vietnam"


def test_table_with_struck_extended_zone_and_excluded_rows(countries):
    html = """<html><body><h1>FOO 2027</h1><h2>Important Dates (UTC-12h)</h2><table>
    <tr><td>Paper Submission</td><td><del>March 1, 2027</del> March 15, 2027</td></tr>
    <tr><td>Abstract registration</td><td>Feb 20, 2027 23:59 AoE</td></tr>
    <tr><td>Notification</td><td>May 1, 2027 (extended from April 20, 2027)</td></tr>
    <tr><td>Workshop proposals</td><td>Jan 10, 2027</td></tr>
    <tr><td>Conference</td><td>June 10-12, 2027</td></tr>
    <tr><td>Camera ready</td><td>May 20, 2025</td></tr>
    </table><h2>Venue</h2><p>Hanoi, Vietnam</p></body></html>"""
    result = official.extract_page(html, "FOO", 2027, None, countries)
    found = by_type(result["milestones"])
    assert found["submission"]["at"] == "March 15, 2027"
    assert found["submission"]["previous"] == ["March 1, 2027"]
    assert found["submission"]["timezone"] == "UTC-12"
    assert found["abstract"]["at"] == "Feb 20, 2027 23:59"
    assert found["abstract"]["timezone"] == "AoE"
    assert found["notification"]["at"] == "May 1, 2027"
    assert found["notification"]["previous"] == ["April 20, 2027"]
    # 2025 is too early for a 2027 edition.
    assert "camera_ready" not in found
    assert result["when"] == "June 10-12, 2027"
    assert result["location"] == "Hanoi, Vietnam"


def test_vietnamese_labels(countries):
    html = """<html><body><h2>REV-ECIT 2026</h2><h3>Thời hạn quan trọng</h3><ul>
    <li>Hạn nộp: 15/10/2026</li><li>Hạn thông báo kết quả: 20/11/2026</li>
    <li>Hạn nộp bản in: 26/11/2026</li><li>Ngày diễn ra Hội nghị: 19/12/2026</li></ul></body></html>"""
    result = official.extract_page(html, "REV-ECIT", 2026, None, countries)
    found = by_type(result["milestones"])
    assert found["submission"]["at"] == "15/10/2026"
    assert found["notification"]["at"] == "20/11/2026"
    assert found["camera_ready"]["at"] == "26/11/2026"
    assert result["when"] == "19/12/2026"


def test_dates_without_label_are_ignored(countries):
    html = """<html><body><h1>BAR 2027</h1><p>News</p><p>02 Nov 2026</p><p>Submission system is opened.</p>
    <p>We met on 3 March 2027 in the lab.</p><div>Deadline extended – BAR 2027</div></body></html>"""
    result = official.extract_page(html, "BAR", 2027, None, countries)
    assert result["milestones"] == []
    assert result["when"] is None
    assert result["location"] is None


def test_ambiguous_line_is_skipped(countries):
    html = """<html><body><h2>Important dates</h2><ul>
    <li>Paper submission: March 1, 2027 or March 8, 2027</li></ul></body></html>"""
    result = official.extract_page(html, "BAZ", 2027, None, countries)
    assert result["milestones"] == []


@pytest.mark.parametrize("label, expected", [
    ("Manuscript submission deadline", "submission"),
    ("Full-text Submission Deadline", "submission"),
    ("Deadline for Abstract submission", "abstract"),
    ("Notification of paper acceptance", "notification"),
    ("Camera-ready deadline", "camera_ready"),
    ("Early-bird registration", "registration"),
    ("Paper registration", "submission"),
    ("Hạn nộp bản in", "camera_ready"),
    ("Toàn văn báo cáo", "submission"),
    ("Abstract acceptance", None),
    ("Workshop proposals due", None),
    ("Submission system opens", None),
    ("Estimated review", None),
    ("", None),
])
def test_milestone_type(label, expected):
    assert official.milestone_type(label) == expected


def test_read_site_follows_date_link(countries):
    dates_page = """<html><body><h2>Important Dates</h2><ul>
    <li>Paper submission: 15 January 2027</li><li>Notification: 1 March 2027</li></ul></body></html>"""
    client = FakeClient({
        "https://iccies.tdtu.edu.vn/2027/": (200, page("iccies-2027.html")),
        "https://iccies.tdtu.edu.vn/2027/dates/": (200, dates_page),
    })
    result = official.read_site(client, "https://iccies.tdtu.edu.vn/2027/", "ICCIES", 2027, ICCIES_NAME,
                                countries, lambda: True)
    assert [url for url, _ in client.log] == ["https://iccies.tdtu.edu.vn/2027/", "https://iccies.tdtu.edu.vn/2027/dates/"]
    assert result["source_url"] == "https://iccies.tdtu.edu.vn/2027/dates/"
    assert by_type(result["milestones"])["submission"]["at"] == "15 January 2027"
    assert result["when"] == "13 - 15 April 2027"


def test_select_editions():
    today = date(2026, 12, 15)
    editions = [
        {"id": "a-2027", "acronym": "A", "year": 2027, "start": "2027-05-01", "end": "2027-05-03",
         "homepage": "https://a.example.org/", "country": {"value": "VN", "status": "resolved"},
         "milestones": [{"type": "submission", "track": "main", "at": "x", "status": "confirmed", "time_assumed": False}]},
        {"id": "b-2027", "acronym": "B", "year": 2027, "start": None, "homepage": "https://b.example.org/",
         "country": {"value": None, "status": "unknown"}, "milestones": []},
        {"id": "c-2027", "acronym": "C", "year": 2027, "start": "2027-06-01", "homepage": "https://easychair.org/cfp/C",
         "milestones": []},
        {"id": "d-2026", "acronym": "D", "year": 2026, "start": "2026-01-01", "homepage": "https://d.example.org/",
         "milestones": []},
        {"id": "e-2027", "acronym": "E", "year": 2027, "start": "2027-07-01", "end": "2027-07-02",
         "homepage": "https://e.example.org/", "country": {"value": "FR", "status": "resolved"},
         "milestones": [{"type": "submission", "track": "main", "at": "x", "status": "confirmed", "time_assumed": True}]},
    ]
    chosen = official.select_editions(editions, today)
    assert [edition["id"] for edition, _ in chosen] == ["b-2027", "e-2027"]
    assert chosen[0][1] == ["submission", "dates", "country"]
    assert chosen[1][1] == ["confirmed"]


def test_series_config_is_well_formed():
    series = official.load_series()
    slugs = [entry["slug"] for entry in series]
    assert len(slugs) == len(set(slugs)) >= 10
    for entry in series:
        assert entry["kind"] in ("international", "national")
        assert bool(entry.get("url_template")) != bool(entry.get("homepage"))
        if entry.get("url_template"):
            assert "{year}" in entry["url_template"]
        assert entry["acronym"] and entry["name"]


def test_run_builds_valid_records():
    series = yaml.safe_load("""
- slug: atmae
  acronym: ATMAE
  name: International Conference on Advanced Technologies in Mechanical, Automotive and Energy Engineering
  kind: international
  url_template: https://atmae{year}.udn.vn/
  topics: [Power Systems]
- slug: gone
  acronym: GONE
  name: Gone Conference
  kind: national
  homepage: https://gone.example.vn/
""")
    edition = {"id": "gsets-2027", "acronym": "GSETS", "year": 2027, "name": GSETS_NAME, "start": None, "end": None,
               "homepage": "https://www.hutech.edu.vn/gsets2027", "country": {"value": None, "status": "unknown"},
               "milestones": []}
    client = FakeClient({
        "https://atmae2027.udn.vn/": (200, page("atmae-2027.html")),
        "https://www.hutech.edu.vn/gsets2027": (200, page("gsets-2027.html")),
        "https://gone.example.vn/": (403, ""),
    })
    lines = []
    records, visits = official.run(client, date(2026, 12, 15), [edition], series, "2026-12-15T04:07:00Z",
                                   log=lines.append)
    ids = sorted(record["source_id"] for record in records)
    assert ids == ["atmae-2027", "gsets-2027"]
    assert any("gone" in line and "403" in line for line in lines)
    assert any("atmae2026" in line and "404" in line for line in lines)
    for record in records:
        jsonschema.validate(record, SCHEMA)
        assert record["source"] == "official"
    atmae = next(record for record in records if record["source_id"] == "atmae-2027")
    assert atmae["country"] == "Vietnam"
    assert atmae["extra"]["series"] == "atmae"
    built = candidate(source="official", **{key: value for key, value in atmae.items() if key != "source"})
    assert built["acronym"] == "ATMAE" and built["year"] == 2027
    assert built["country_hint"] == "Vietnam"
    assert built["start"] == "2027-07-16" and built["end"] == "2027-07-17"
    assert {item["type"]: item["at"][:10] for item in built["milestones"]} == {
        "submission": "2027-02-15", "notification": "2027-04-19", "camera_ready": "2027-04-30",
        "registration": "2027-05-07"}
    assert all(item["status"] == "confirmed" for item in built["milestones"])
    gsets = next(record for record in records if record["source_id"] == "gsets-2027")
    assert gsets["extra"]["edition_id"] == "gsets-2027"
    built = candidate(source="official", **{key: value for key, value in gsets.items() if key != "source"})
    assert built["acronym"] == "GSETS" and built["year"] == 2027
    assert built["start"] == "2027-04-08" and built["end"] == "2027-04-10"
    abstract = next(item for item in built["milestones"] if item["type"] == "abstract")
    assert abstract["at"].startswith("2026-11-23") and abstract["previous"][0].startswith("2026-11-07")


def test_stable_homepage_uses_the_named_edition():
    series = [{"slug": "x", "acronym": "XCONF", "name": "X Conference on Things", "kind": "national",
               "homepage": "https://x.example.vn/"}]
    html = """<html><body><h1>XCONF 2026</h1><h2>Important dates</h2>
    <ul><li>Paper submission: 1 July 2026</li></ul></body></html>"""
    client = FakeClient({"https://x.example.vn/": (200, html)})
    records, _ = official.run(client, date(2026, 12, 15), [], series, "2026-12-15T04:07:00Z", log=lambda line: None)
    assert [record["source_id"] for record in records] == ["x-2026"]
    assert records[0]["milestones"][0]["at"] == "1 July 2026"


def test_request_cap_stops_the_run():
    series = [{"slug": "s%d" % index, "acronym": "S%d" % index, "name": "S", "kind": "national",
               "homepage": "https://s%d.example.vn/" % index} for index in range(5)]
    client = FakeClient({})
    official.run(client, date(2026, 12, 15), [], series, "2026-12-15T04:07:00Z", max_requests=2,
                 log=lambda line: None)
    assert len(client.log) == 2


def test_city_tail_drops_leading_words():
    from pipeline.adapters.official_pages import city_tail
    assert city_tail("Transportation in Quy Nhon") == "Quy Nhon"
    assert city_tail("We look forward to welcoming the community to Ho Chi Minh City") == "Ho Chi Minh City"
    assert city_tail("Da Nang City") == "Da Nang City"
    assert city_tail("VinUniversity") == "VinUniversity"


def test_series_leave_part_of_the_cap_for_gap_filling():
    series = [{"slug": "s%d" % index, "acronym": "S%d" % index, "name": "S", "kind": "national",
               "homepage": "https://s%d.example.vn/" % index} for index in range(20)]
    editions = [{"id": "b-2027", "acronym": "B", "year": 2027, "start": None, "homepage": "https://b.example.org/",
                 "milestones": []}]
    client = FakeClient({})
    official.run(client, date(2026, 12, 15), editions, series, "2026-12-15T04:07:00Z", max_requests=10,
                 log=lambda line: None, reference_share=0.6)
    visited = [url for url, _ in client.log]
    assert any(url.startswith("https://b.example.org/") for url in visited)
    assert len([url for url in visited if ".example.vn" in url]) <= 6


def test_reference_slug_is_the_acronym():
    targets = official.reference_targets(
        [{"acronym": "NDSS", "name": "Network and Distributed System Security Symposium", "field": "security",
          "aliases": ["ISOC NDSS"], "homepage": "https://www.ndss-symposium.org/"}], [], date(2026, 12, 15))
    assert targets[0]["series"]["slug"] == "ndss"


def test_series_page_leads_to_the_edition_site():
    links = [("/esorics/past", "Past editions"), ("https://www.esorics2026.org/", "ESORICS 2026"),
             ("https://www.esorics2027.org", "ESORICS 2027 will be held in Vienna")]
    assert official.edition_link("https://conf.laas.fr/esorics", links, "ESORICS", 2027) == "https://www.esorics2027.org"
    assert official.edition_link("https://ieee-icnp.org/", [("https://icnp27.cs.ucr.edu/", "IEEE ICNP")],
                                 "ICNP", 2027) == "https://icnp27.cs.ucr.edu/"
    assert official.edition_link("https://ieee-icnp.org/", [("https://icnp26.cs.ucr.edu/", "")], "ICNP", 2027) is None


def test_reference_homepage_follows_the_edition_site():
    series_page = ('<html><body><h1>ESORICS</h1><p>ESORICS 2027 will be held in Vienna, Austria.</p>'
                   '<a href="https://www.esorics2027.org/">ESORICS 2027</a></body></html>')
    edition_site = ('<html><body><h1>ESORICS 2027</h1><h2>Important Dates</h2><ul>'
                    '<li>Paper submission deadline: April 10, 2027</li>'
                    '<li>Notification: June 20, 2027</li></ul></body></html>')
    client = FakeClient({"https://conf.laas.fr/esorics": (200, series_page),
                         "https://www.esorics2027.org/": (200, edition_site)})
    reference = [{"acronym": "ESORICS", "name": "European Symposium on Research in Computer Security",
                  "field": "security", "homepage": "https://conf.laas.fr/esorics"}]
    records, _ = official.run(client, date(2026, 12, 15), [], [], "2026-12-15T04:07:00Z", max_requests=20,
                              log=lambda line: None, reference=reference)
    assert len(records) == 1
    assert records[0]["year"] == 2027 and records[0]["homepage"] == "https://www.esorics2027.org/"
    assert any(m["type"] == "submission" for m in records[0]["milestones"])
